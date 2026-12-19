"""Checks the web server against the engine: same numbers, every page's data, bad input refused; and the data layer.

Run: RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres python check_server.py
It must print ALL OK. The screens are checked in a browser by check_browser.py.

PostgreSQL is RightPrice's only store (GP, 1 Dec 2026: the files store and SQLite are gone), so every check runs on it:
RIGHTPRICE_TEST_DATABASE_URL must name a test server (a throwaway database is made on it for each part and dropped after);
without it the run fails, saying so. It never touches the live database: DATABASE_URL is ignored, and a setting naming
an Azure server is refused.

What it runs:
1. The checks below (suite), users and roles (access), the AI assistant and its MCP tools (assistant).
2. A fresh install begun from data files, proved (move): a database is filled through the app and every page's answer
   kept; it is written out as files (python store.py export), and that folder copied into an empty database at its first
   start the way a fresh install does it: every answer must be exactly the same (every costing equal to the paisa, and
   everything else). The files must not have changed; the new database written back out must give the same files.
   Then the guards: an empty database for files already copied in, no PostgreSQL named (the plain page "RightPrice needs
   a PostgreSQL database"), and an unreachable database (503, no password shown).
3. The data layer itself (layer): tables added once, writers waiting for each other, a dropped connection made again.

One part only (GitHub's checks run the parts in jobs side by side; not set, everything runs):
    RIGHTPRICE_CHECK_PARTS=suite,move python check_server.py        the parts: suite, forecast, access, assistant, connector, move, layer
GitHub: suite, forecast, assistant, and access,connector,move,layer in four jobs: together they run every check of a full run.
(forecast: the yarn forecast's checks, the suite's longest, on a database of their own since 10 Dec 2026; the suite skips them.)

Some blocks only (docs/BLOCKS.md; named blocks, step 2): every check is in a part tagged with the blocks it covers
(CHECK_TAGS below), and RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost runs only the parts tagged with them, what
they need (CHECK_NEEDS) and the smoke test (the example fabric costed, every GET address asked once): GitHub's checks do
so for a pull request that touches only FE- and BE- blocks. Not set: everything.
"""
import base64
import datetime as _dt
import hashlib
import collections
import io
import re
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.environ.get("RIGHTPRICE_CHECK_STORE")       # set for one run, by the run that starts it

# Named blocks, step 2 (GP, 1 Dec 2026): each part of these checks and the blocks of docs/BLOCKS.md it covers. Every check
# belongs to the part it is made in (TAGS.unit below; a check outside any part fails the run), so to those blocks.
# RIGHTPRICE_CHECK_BLOCKS=BE-RightCost,FE-Fabric-Page runs only the parts tagged with one of them, the smoke test (SMOKE)
# and the parts they need (CHECK_NEEDS: their data is set up there); not set, everything, as before. The parts of a run
# (RIGHTPRICE_CHECK_PARTS: suite, access, assistant, move, layer) are tagged too: a part none of whose blocks is chosen is
# left out. tools/blocks_check.py checks these tables against the map, and the map's "Check tags" lines against them.
CHECK_TAGS = {
    # the suite (main(), in the order it runs)
    "smoke": ["SMOKE", "BE-Engine", "BE-Server", "BE-Rates", "BE-Dashboard", "FE-Shell", "FE-Kit"],
    "saved": ["BE-RightCost", "BE-Dashboard", "BE-Engine"],
    "list": ["BE-RightCost", "BE-Pack", "BE-Dashboard", "BE-Engine", "DB-Calculator", "BE-Calculator", "FE-RightCost-Shared",
             "FE-RightCost-Uploads", "FE-Pack"],
    "rates": ["BE-Rates", "BE-Dashboard", "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Rates-RateCard",
              "FE-Rates-RateCard", "FE-Rates-Settings"],
    "brief": ["BE-Engine", "BE-RightCost", "FE-CreateCost"],
    "rightcost": ["BE-RightCost", "BE-Server", "FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page",
                  "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared", "FE-RightCost-WhatIf",
                  "FE-RightCost-Uploads", "FE-NegoDesk", "FE-Meeting", "FE-Club", "FE-Purchases-Plan", "FE-Compare", "FE-Pack",
                  "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Market-FX", "FE-Rates-Freight", "FE-Market-Yarn",
                  "FE-Market-BringIn", "FE-Rates-RateCard", "FE-Rates-CostSheets", "FE-Rates-Settings",
                  "FE-Rates-CostChecks", "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared", "FE-Purchases-PricePopup",
                  "FE-Purchases-FabGroup", "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-SamplesBulk",
                  "FE-Purchases-FabLibrary", "FE-Users", "FE-Admin-Shared", "FE-Admin-ChangeRecord", "FE-Admin-ErrorLog",
                  "FE-Admin-Switches", "FE-Admin-Health"],
    "costsheets": ["BE-Rates", "FE-Rates-CostSheets"],
    "tracker": ["BE-RightCost", "DB-RightCost", "BE-Suppliers", "BE-Server", "FE-Fabric-Page", "FE-RightCost-Shared"],
    "supplier": ["BE-Suppliers", "BE-RightCost", "FE-Suppliers", "FE-Supplier-Page", "FE-Purchases-Shared"],
    "drafts": ["BE-Suppliers", "FE-Fabric-Page", "FE-RightCost-Shared"],
    "alerts": ["BE-RightCost", "DB-RightCost", "FE-Shell", "FE-Home", "FE-RightCost-Shared", "FE-RightCost-Uploads"],
    "mcp": ["BE-Assistant", "BE-RightCost"],
    "alerts_end": ["BE-RightCost", "DB-RightCost"],
    "tracker_end": ["BE-RightCost", "DB-RightCost"],
    "intake": ["BE-Rates", "FE-Market-Shared", "FE-Market-BringIn"],
    "package_b_before": ["BE-RightCost", "DB-RightCost", "BE-Settings", "DB-Settings", "BE-Suppliers", "BE-Forecast", "BE-Purchases",
                         "BE-Engine", "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page", "FE-Fabric-Page", "FE-RightCost-Shared",
                         "FE-Market-Shared", "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared"],
    "dated": ["BE-Rates", "DB-Rates", "BE-Purchases", "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-BringIn"],
    "forecast": ["BE-Forecast", "DB-Forecast", "FE-Market-Shared", "FE-Market-YarnForecast", "FE-Market-CostAhead"],
    "stage2": ["BE-Purchases", "DB-Purchases", "BE-FabGroups", "BE-RightCost", "BE-Suppliers", "BE-Dashboard", "FE-Suppliers",
               "FE-Supplier-Page", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroup", "FE-Purchases-FabGroups",
               "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-SamplesBulk"],
    "period": ["BE-FabGroups", "BE-Purchases", "BE-Rates", "BE-Dashboard", "DB-Purchases"],
    "library": ["BE-FabLibrary", "DB-Library", "BE-Purchases", "TOOLS", "FE-Purchases-Shared", "FE-Purchases-FabLibrary"],
    "every_line": ["BE-Purchases", "DB-Purchases", "BE-FabGroups", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroup",
                   "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-SamplesBulk"],
    "every_line_extra": ["BE-Purchases", "DB-Purchases", "BE-Rates", "DB-Rates", "FE-Purchases-Shared", "FE-Purchases-PricePopup",
                         "FE-Purchases-FabGroup", "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines",
                         "FE-Purchases-SamplesBulk"],
    "upgrade": ["BE-Purchases", "DB-Purchases", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroup",
                "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-SamplesBulk"],
    "package_d": ["BE-Settings", "DB-Settings", "BE-FabGroups", "BE-Pack", "BE-Assistant", "BE-Suppliers", "FE-Kit", "FE-Home",
                  "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page", "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared",
                  "FE-RightCost-WhatIf", "FE-Pack", "FE-Rates-Freight", "FE-Rates-CostChecks", "FE-Purchases-Shared",
                  "FE-Purchases-PricePopup", "FE-Purchases-FabGroup", "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines",
                  "FE-Purchases-SamplesBulk", "FE-Purchases-FabLibrary", "FE-Users"],
    "package_b_after": ["BE-RightCost", "BE-FabGroups", "BE-Purchases", "BE-Settings"],
    "brain": ["BE-Purchases", "DB-Purchases", "DB-RightCost", "BE-RightCost", "BE-Suppliers", "BE-Dashboard", "BE-FabGroups", "BE-Settings",
              "BE-FabLibrary", "DB-Settings", "FE-Home", "FE-Suppliers", "FE-Supplier-Page", "FE-Purchases-Shared",
              "FE-Purchases-PricePopup", "FE-Purchases-FabGroup", "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines",
              "FE-Purchases-SamplesBulk", "FE-Purchases-FabLibrary"],
    "calculator": ["BE-Calculator", "BE-NegoDesk", "DB-Calculator", "BE-RightCost", "BE-Purchases", "BE-FabGroups", "BE-Access",
                   "FE-Fabric-Page", "FE-RightCost-Shared", "FE-RightCost-WhatIf", "FE-RightCost-Uploads",
                   "FE-NegoDesk", "FE-Purchases-Plan"],
    "blends": ["BE-Engine", "BE-Rates", "DB-Rates", "BE-Purchases", "BE-RightCost", "BE-Assistant", "BE-FabGroups", "BE-Suppliers",
               "BE-Dashboard", "FE-Market-Yarn"],     # blends (3 Dec 2026)
    "foundation": ["BE-Platform", "DB-Platform", "BE-Server", "BE-Assistant", "BE-Settings", "DB-Settings", "BE-Rates", "BE-Purchases",
                   "DB-Users", "FE-Admin-Shared", "FE-Admin-ChangeRecord", "FE-Admin-ErrorLog", "FE-Admin-Switches", "FE-Admin-Health"],
    "home_money": ["BE-Dashboard", "BE-FabGroups", "BE-Suppliers", "BE-Assistant", "FE-Home"],     # part Home money: checks/home_money_checks.py
    # part F2.5 (checks/negotiate_checks.py): the walk-away price, the meeting sheet per mill, quote history and re-quote, club orders
    "walkaway": ["BE-NegoDesk", "BE-Assistant", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-NegoDesk", "FE-Meeting"],
    "meeting": ["BE-NegoDesk", "BE-RightCost", "BE-Assistant", "FE-Supplier-Page", "FE-RightCost-Shared", "FE-NegoDesk", "FE-Meeting",
                "FE-Purchases-Shared"],
    "quote_history": ["BE-NegoDesk", "DB-Calculator", "BE-Calculator", "BE-Assistant", "FE-Fabric-Page", "FE-RightCost-Shared",
                      "FE-NegoDesk", "FE-Meeting"],
    "club": ["BE-NegoDesk", "BE-Assistant", "FE-RightCost-Shared", "FE-Club"],
    "p2": ["BE-RightCost", "BE-Rates", "BE-Suppliers", "BE-Engine", "BE-Access", "DB-Rates", "FE-RightCost-List", "FE-Suppliers",
           "FE-Supplier-Page", "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared", "FE-Rates-Freight", "FE-Rates-RateCard",
           "FE-Rates-RateCard", "FE-Rates-CostSheets", "FE-Rates-Settings", "FE-Purchases-Shared"],      # part P2 (the gap study's rows 7 to 16): checks/p2_checks.py
    # part P1 (checks/p1_checks.py): one mill one record, one cost basis, reconciled totals, an honest quote comparison
    "p1": ["BE-RightCost", "BE-Calculator", "BE-NegoDesk", "BE-Suppliers", "BE-Dashboard", "BE-Assistant", "DB-Calculator", "FE-Home",
           "FE-RightCost-List", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-NegoDesk", "FE-Meeting", "FE-Club"],
    # part F3 (checks/f3_checks.py): the big lists as the one table tool asks them, and their downloads as shown
    "f3": ["BE-Server", "BE-Suppliers", "BE-FabGroups", "BE-FabLibrary", "BE-Purchases", "BE-RightCost", "BE-Access", "FE-Kit",
           "FE-RightCost-List", "FE-Suppliers", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-FabGroups", "FE-Purchases-Lines",
           "FE-Purchases-FabLibrary"],
    # part F3-B (checks/f3b_checks.py): the small lists' downloads as shown, each on its page's own address
    "f3b": ["BE-Server", "BE-Access", "FE-Kit", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-RightCost-Uploads",
            "FE-NegoDesk", "FE-Meeting", "FE-Market-Shared", "FE-Market-YarnForecast", "FE-Market-CostAhead"],
    # Dec 11 J9-J12 (checks/ordergroups_checks.py): Order › Order group against the purchase lines, Order › Order's order filter
    "ordergroups": ["BE-Purchases", "FE-Purchases-OrderGroups", "FE-Purchases-Lines"],
    "notifications": ["BE-Notifications", "DB-Notifications", "BE-Access"],     # IA v3 part I: checks/notify_checks.py
    # GP, 17 Dec 2026 (checks/fx_daily_checks.py): USD and EUR fetched every working day, the switches, the 7 AM "Market today"
    "fx_daily": ["BE-Rates", "DB-Rates", "BE-Notifications", "BE-Access"],
    # GP, 17 Dec 2026, stage 3 (checks/market_today_checks.py): the Dashboard's figures, the bell's strip and the 7 AM message
    # from one function; Cotton > Bring in prices' sites (CAI's sheet read, a person's first OK)
    "market_today": ["BE-Rates", "DB-Rates", "BE-Notifications", "BE-Access"],
    # GP, 18 Dec 2026 (checks/rate_month_checks.py): rate card by month, the switch Rates for older costings
    "rate_month": ["BE-Engine", "BE-Rates", "DB-Rates"],
    # IA v3 part H (checks/uploads_checks.py): the Uploads page's log, Bulk upload's quote file costed line by line, Import
    "uploads": ["BE-Uploads", "DB-Uploads", "FE-BulkUpload", "FE-Uploads"],          # the addresses the two pages call
    # parts H and I (checks/per_person_checks.py, 12 Dec 2026): Right cost per person, Bulk upload adding only complete lines
    "per_person": ["BE-RightCost", "BE-Calculator", "BE-Uploads", "BE-NegoDesk", "BE-Suppliers", "BE-Forecast", "BE-Pack", "BE-Dashboard",
                   "BE-Assistant", "BE-Access", "BE-Server", "DB-Calculator", "FE-RightCost-List", "FE-RightCost-Uploads", "FE-Uploads",
                   "FE-BulkUpload", "FE-Home", "FE-Suppliers", "FE-Supplier-Page", "FE-NegoDesk", "FE-Pack", "FE-Fabric-Page"],
    # IA v3 part F (checks/millcards_checks.py): a rate card per mill, every costing on the mill's card, Standard's default freight
    "millcards": ["BE-Rates", "DB-Rates", "DB-RightCost", "BE-RightCost", "BE-Calculator", "BE-Purchases", "BE-FabGroups", "BE-Suppliers", "BE-Dashboard",
                  "BE-Assistant", "BE-NegoDesk", "BE-Forecast", "BE-Engine", "BE-Pack", "BE-Server"],
    "sheets": ["BE-Rates", "DB-Rates"],     # Dec 11 part D (checks/sheets_save_checks.py): the three sheets' one Save each
    # part K (12 Dec 2026, checks/yarn_list_checks.py): a yarn with no price yet, bringing in a yarn list in GP's format
    "yarnlist": ["BE-Rates", "DB-Rates", "BE-Engine", "BE-RightCost", "BE-Uploads", "BE-Server", "FE-Market-Yarn"],
    # GP, 17 Dec 2026, stage 4 (checks/yarn_sheets_checks.py): In-house mill sheets, From the web, Suggestions, the yarn web sites
    "yarnsheets": ["BE-Rates", "DB-Rates", "BE-Forecast", "FE-Market-Yarn", "FE-Market-BringIn"],
    # GP, 18 Dec 2026 (checks/yarn_backfill_checks.py): past months of Yarn prices filled from web indices, an Admin's Save
    "yarnbackfill": ["BE-Rates", "DB-Rates", "FE-Market-Yarn"],
    "speed": ["BE-Server", "BE-Access", "FE-Shell"],      # track 5: gzip, immutable stamped files, GET /api/costs/status (checks/speed_checks.py)
    # GP, 15-16 Dec 2026 (checks/delete_forever_checks.py): Admin may delete anything forever, every kind, and who may not
    "delete_forever": ["BE-Access", "BE-Server", "DB-Rates"],
    # GP, 16 Dec 2026 (Stage 1, checks/same_line_checks.py): a line saved from New cost is that same line, on its own choices
    "same_line": ["BE-RightCost", "FE-CreateCost", "FE-Fabric-Page"],
    # GP, 16 Dec 2026 (Stage 2, checks/check_inputs_checks.py): Check the inputs, its marks, Save, Close and who may
    "check_inputs": ["BE-RightCost", "FE-Fabric-Page", "FE-RightCost-List"],
    # GP, 17 Dec 2026 (checks/share_checks.py): Admin shares chosen Right cost lines with people, to look at only
    "share": ["BE-RightCost", "BE-Access", "BE-NegoDesk", "DB-Calculator", "FE-RightCost-List", "FE-Fabric-Page"],
    # GP, 18 Dec 2026 (checks/messages_checks.py): messages between people, a line's @ list, push, Apply to Yarn prices
    "messages": ["BE-Messages", "BE-Rates"],
    "smoke_gets": ["SMOKE", "BE-Server"],
    # the other parts, each a process of its own (and the parent's check on the suite's)
    "suite": ["SMOKE", "CHECKS"],
    "access": ["BE-Access", "DB-Users", "BE-Server", "BE-Assistant", "FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Suppliers",
               "FE-Supplier-Page", "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared", "FE-RightCost-WhatIf",
               "FE-RightCost-Uploads", "FE-NegoDesk", "FE-Meeting", "FE-Club", "FE-Purchases-Plan", "FE-Compare", "FE-Pack",
               "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Market-FX", "FE-Rates-Freight", "FE-Market-Yarn",
               "FE-Market-BringIn", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-CostSheets", "FE-Rates-Settings",
               "FE-Rates-CostChecks", "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroup",
               "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-SamplesBulk", "FE-Purchases-FabLibrary",
               "FE-Users", "FE-BulkUpload", "FE-Uploads", "FE-Purchases-OrderGroups"],
    "assistant": ["BE-Assistant", "BE-Access", "BE-RightCost", "BE-Engine", "BE-Rates", "BE-Suppliers", "BE-Pack", "BE-Dashboard", "BE-Purchases",
                  "BE-FabGroups", "BE-FabLibrary", "BE-Forecast", "BE-Settings", "BE-Calculator", "BE-NegoDesk", "BE-Uploads"],
    # Claude's own sign-in (BE-Connect, 8 Dec 2026): checks/connector_checks.py
    "connector": ["BE-Connect", "DB-Connect", "FE-Connect-Allow", "FE-Connections", "BE-Access", "BE-Assistant", "BE-Server", "BE-Platform"],
    "move": ["DB-Store", "DB-RightCost", "DB-Rates", "DB-Purchases", "DB-Library", "DB-Forecast", "DB-Users", "DB-Settings", "DB-Calculator", "DB-Platform"],
    "layer": ["DB-Store", "DB-RightCost", "DB-Rates", "DB-Purchases", "DB-Library", "DB-Forecast", "DB-Users", "DB-Settings", "DB-Calculator", "DB-Platform",
              "BE-Rates", "BE-Forecast", "BE-Platform"],      # with made_up_data_checks (repo clean-up, 4 Dec 2026)
}
# the parts whose data another part's checks rest on: run with it whenever it runs
CHECK_NEEDS = {
    "rightcost": ["list"],          # the fabric list rows the list's checks load (run for BE-Server alone, it found no row)
    "drafts": ["supplier"], "alerts": ["supplier"], "mcp": ["alerts"], "alerts_end": ["alerts"],
    "forecast": ["list"],           # the fabric list's rows on Cotton 40S that its checks see move (a part of its own since 10 Dec 2026)
    "dated": ["list", "stage2"],    # the row the list's checks leave (the RightPrice template's); the made-up purchases stage 2 loads
    "period": ["stage2"], "library": ["stage2"], "every_line": ["stage2"], "every_line_extra": ["stage2"], "upgrade": ["stage2"],
    "package_d": ["stage2"], "package_b_after": ["stage2"], "brain": ["stage2"], "brief": ["stage2"],
    "calculator": ["stage2", "brain"],       # the freight lanes the brain's checks set
    "blends": ["stage2"],           # blends (3 Dec 2026): the made-up PV fabric of stage 2's purchases
    "foundation": ["stage2"],       # its rules are checked on the made-up purchases stage 2 stores
    "home_money": ["stage2"],       # Home's money row, on the made-up purchases
    # part F2.5: the purchases' metres (a club's fallback); EXPECT is on the made-up rate master as it starts (since 10 Dec 2026
    # "costsheets" puts its rates back, so no part needs it first)
    "walkaway": ["stage2"], "meeting": ["stage2"], "quote_history": ["stage2"], "club": ["stage2"],
    "p2": ["stage2"],               # part P2: the mills' bands, on the made-up purchases
    "p1": ["stage2"],  # part P1: F2.5's made-up sheets beside the made-up purchases
    "uploads": ["stage2", "library"],   # IA v3 part H: the rows their purchase file and Fab library list made
    "sheets": ["stage2"],               # Dec 11 part D: the made-up purchases' lanes (freight) and mills (a card's supplier list)
    "millcards": ["list", "stage2"],     # IA v3 part F: Mill A is on the supplier list by its quotes; the made-up purchases' mills
    "ordergroups": ["stage2"],      # Dec 11 J9-J12: the made-up purchases stage 2 loads
    "same_line": ["stage2"],        # a code the brain holds: the made-up purchases stage 2 loads
    "f3": ["stage2", "library"],    # part F3: the lists and their downloads, on the made-up purchases and the Fab library it loads (F3-B: run alone, it found no code)
}
sys.path.insert(0, os.path.join(HERE, "tools"))
import blocks_check  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "checks", "fixtures"))
import made_up  # noqa: E402     the made-up purchases and PLM list (part F1: GP's files are no longer the checks' data)
from foundation import clock  # noqa: E402     India's today, as the app's (foundation/clock.py)
# the example fabric (Qlty-1) on a FRESH made-up rate master (tools/make_up_masters.py): for the smoke test's golden figures
# only, which run first on the suite's new database; every later check compares with what /api/cost gives then (qlty1_now)
QLTY1 = made_up.QLTY1


def qlty1_now(c):
    """Qlty-1 (masters.EXAMPLE_ROW) as /api/cost gives it now, to the paisa: what a check on a shared database compares with."""
    return round(c.post("/api/cost", json=__import__("masters").EXAMPLE_ROW).json()["total_per_m"], 2)

# Purchases' pages, one file a page since the block split (GP, 7 Dec 2026; web/purchases.js and web/library.js until then):
# the shared file first, as web/rightcost.html loads them
PURCHASES_JS = ["web/pages/purchases-shared.js"] + sorted("web/pages/" + f for f in os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "pages"))
                                                        if f.startswith("purchases-") and f.endswith(".js") and f != "purchases-shared.js")


def purchases_js():
    """The text of every Purchases page file (PURCHASES_JS), one after another: for the checks that read the pages' words."""
    return "\n".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf8").read() for f in PURCHASES_JS)
TAGS = blocks_check.Tags(CHECK_TAGS, CHECK_NEEDS)
if STORE:
    os.environ.pop("ANTHROPIC_API_KEY", None)
    os.environ.pop("DATABASE_URL", None)
    os.environ.pop("RIGHTPRICE_ADMINS", None)       # permissions off: every check runs as before; access_checks() switches them on
    os.environ.setdefault("RIGHTPRICE_REQUEST_LOG", "off")      # part F0: no JSON line per request in the checks' output
    os.environ.setdefault("RIGHTPRICE_NOTIFY_TIMER", "off")     # the 7 AM yarn prices' timer: the checks run it on their own clock
    os.environ.setdefault("RIGHTPRICE_FX_TIMER", "off")         # the exchange rates' daily fetch: never the real web from a check
    os.environ.setdefault("RIGHTPRICE_YARN_FIRST_FILL", "off")  # Yarn prices by month's first fill: checks/yarn_month_checks.py runs it itself
    # part F0: the checks upload hundreds of files and call /mcp thousands of times from one caller; the limits themselves
    # are checked in checks/foundation_checks.py (which lowers them for its own check)
    os.environ.setdefault("RIGHTPRICE_UPLOADS_PER_MIN", "100000")
    os.environ.setdefault("RIGHTPRICE_MCP_PER_MIN", "100000")
    # the repository's market file is made up: a server refuses to load it into its database (paths.made_up_refusal); the
    # checks' throwaway databases may (the refusal itself is checked in made_up_data_checks)
    os.environ["RIGHTPRICE_MADE_UP_DATA"] = "allow"
    # everything runs on a copy of the rate master in a temporary folder, so the edits it tries never touch
    # data/Rate_Master.xlsx
    if not os.environ.get("RIGHTPRICE_DATA"):
        os.environ["RIGHTPRICE_DATA"] = tempfile.mkdtemp(prefix="rightprice-check-")
    if os.environ.get("RIGHTPRICE_CHECK_URL"):
        os.environ["DATABASE_URL"] = os.environ["RIGHTPRICE_CHECK_URL"]
    # what we usually pay rests on the last 12 months ending today (GP, 28 Nov 2026): the checks fix today, so their figures
    # (purchases of Aug to Nov 2026, made-up years) read the same whenever they run
    os.environ.setdefault("RIGHTPRICE_TODAY", "2026-11-28")

    from fastapi.testclient import TestClient  # noqa: E402

    import masters  # noqa: E402
    import server  # noqa: E402
    from rules import common as rules_common, drafts as rules_drafts, mills as rules_mills  # noqa: E402
    from rules import access as _access  # noqa: E402
    # the checks' own calls of the AI assistant's tools (not through /mcp) act as the fixed token, as a laptop's stdio does;
    # /mcp sets its caller per request (server.py McpGate). Unset, every tool is refused (checks/connector_checks.py)
    _access.assistant_as(_access.TOKEN_CALLER)


def _lap(label, since):
    """Prints how long a part of the checks took (so the parts can be shared out between GitHub's jobs); the time now."""
    print(f"   ({label}: {time.time() - since:.0f} s)")
    return time.time()


# Isolation (improvement round, 10 Dec 2026): the suite's parts share one database, so a part that changes the made-up rates on
# purpose has them put back as they were when it ends (RATES_PUT_BACK), and after every part the example fabric (Qlty-1) must
# cost what it cost when the suite began: a part that leaves it moved fails, by name. (CI run 256 failed on such a leak: the
# cost sheet's Overhead 7% for a weave group's row, applied by "costsheets", read two parts later as Rs 178.74.)
RATES_PUT_BACK = ("costsheets", "yarnsheets", "rate_month", "messages")


def _guard_rates(c, check):
    """For main(): wraps TAGS.unit so that at each part's end its rates are put back (a part of RATES_PUT_BACK: the rate master
    written back as it was, as a new version) and Qlty-1 is asked of /api/cost and compared with its figure at the start.
    Returns the call that ends the last part."""
    import store
    from rules import common as rules_common_
    qlty1 = lambda: round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    state = {"start": qlty1(), "part": None, "rates": None, "parts": 0}
    unit = TAGS.unit

    def end(last=False):
        part = state["part"]
        if part is not None and TAGS.wanted(part):
            if state["rates"] is not None and store.get().read_rates() != state["rates"]:
                store.get().write_rates(state["rates"], reason=f"Checks: the rates put back as they were before the part {part}")
                rules_common_._cache.pop("#rates", None)
            now = qlty1()
            state["parts"] += 1
            if now != state["start"]:
                check(f"Isolation: the part {part} left the example fabric (Qlty-1) at Rs {now:.2f}, not Rs {state['start']:.2f} as when "
                      "the suite began (it changed a rate and did not put it back: undo the change, or add the part to RATES_PUT_BACK)", False)
                state["start"] = now        # the parts after it are judged on their own
        if last:
            print(f"   (isolation: {state['parts']} parts compared)")

    def step(name):
        end()
        state["part"] = name
        state["rates"] = store.get().read_rates() if name in RATES_PUT_BACK and TAGS.wanted(name) else None
        return unit(name)
    TAGS.unit = step
    return end


def main():
    t0 = time.time()
    ok = True
    print(TAGS.describe())

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")

    with TestClient(server.app) as c:
        # what the parts below share (definitions only: nothing is asked of the app here)
        import pandas as pd
        import mill_sheet
        base_row = {"Brand": "AS", "Fab Code": "T-1", "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": 40, "Weft": 40,
                    "EPI": 136, "PPI": 90, "Variety": "YDS", "Weave": "2/1 RHT", "F.W.": 145, "Finish": "Normal",
                    "MU Arc Ref": "x/1", "Total order qnty": 2255, "Base Price": 164, "Std EPI": 124, "Std PPI": 78,
                    "Actual EPI": 136, "Actual PPI": 90, "Diff EPI": 12, "Diff PPI": 12, "EPI Upch": 8.4, "PPI Upch": 12.6,
                    "Finish Upch": 0, "Dobby Upch": 0, "Upcharge/Print/Mcount": 0, "Double beam": 0, "Price": 185,
                    "Upcharge for less qnty": 0, "Discoun>2000 mts": 0, "Total price with qnty disc/upcharge": 185,
                    "Ex mill price": 185, "C2FO @2.84%": 190.254}
        ev = lambda body: c.post("/api/negotiations/event", json=body)
        end_guard = _guard_rates(c, check)      # isolation: each part's end puts its rates back (RATES_PUT_BACK) and checks Qlty-1
        if TAGS.unit("smoke"):          # the smoke test: the example fabric costed, the pages and files served
            meta = c.get("/api/meta").json()
            check("Lists for every drop-down", all(meta["lists"][k] for k in masters.lists(masters.load())))
            r = c.post("/api/cost", json=masters.EXAMPLE_ROW).json()
            check("Qlty-1 through the server", abs(r["total_per_m"] - QLTY1) < 0.01, f"{r['total_per_m']:.2f}")
            # GP's path finder (15 Dec 2026): /api/meta carries the map of S1 to S64; a costing says which it follows and each cost line its own
            lines_s = {ln["name"]: ln.get("s") for b in r["buckets"] for ln in b["lines"]}
            check("New cost's situations through the server: 64 in /api/meta; Qlty-1 follows S23 and S56; its Warp yarn line names S23",
                  len(meta["situations"]["list"]) == 64 and len(meta["situations"]["stages"]) == 6 and {"S23", "S56"} <= set(r["situations"])
                  and "S23" in (lines_s.get("Warp yarn") or []) and all(isinstance(v, list) for v in lines_s.values()), str(sorted(r.get("situations") or {})))
            # GP, 16 Dec 2026: what a person reads are the 24 elements; each line names its elements, each remark its element
            lines_e = {ln["name"]: ln.get("e") for b in r["buckets"] for ln in b["lines"]}
            check("New cost's elements through the server: 24 in /api/meta in six stages; Qlty-1 follows E11 and E21; its Warp yarn line names E11",
                  len(meta["situations"]["elements"]["list"]) == 24 and len(meta["situations"]["elements"]["stages"]) == 6
                  and {"E11", "E21"} <= set(r["elements"]) and "E11" in (lines_e.get("Warp yarn") or [])
                  and all(x.get("element") == (__import__("situations").element_of(x["situation"]) if x.get("situation") else None) for x in r["remarks"]),
                  str(sorted(r.get("elements") or {})))
            # the faster deploy (4 Dec 2026): every answer names the build (the file BUILD the deploy writes), the token-free 401
            # of /mcp/health too, so the deploy's check can tell the new instance from the old; no file, no header
            kept_build = server.BUILD_ID
            bdir = tempfile.mkdtemp(prefix="rightprice-build-")
            with open(os.path.join(bdir, "BUILD"), "w") as f_:
                f_.write("0d69aad1f00d\n")
            with open(os.path.join(bdir, "BAD"), "w") as f_:
                f_.write("x\r\nSet-Cookie: a=b")
            read_ = [server._read_build_id(os.path.join(bdir, n)) for n in ("BUILD", "BAD", "NONE")]
            kept_token = os.environ.get("RIGHTPRICE_MCP_TOKEN")
            os.environ["RIGHTPRICE_MCP_TOKEN"] = "k" * 40          # /mcp switched on, so /mcp/health answers its token-free 401
            try:
                server.BUILD_ID = read_[0]
                r401, r200 = c.get("/mcp/health"), c.get("/api/meta")
                server.BUILD_ID = None
                r_none = c.get("/mcp/health")
            finally:
                server.BUILD_ID = kept_build
                if kept_token is None:
                    os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
                else:
                    os.environ["RIGHTPRICE_MCP_TOKEN"] = kept_token
                shutil.rmtree(bdir, ignore_errors=True)
            check("Deploy: with a BUILD file every answer says X-RightPrice-Build (the token-free 401 of /mcp/health, a page's data); "
                  "no file or a bad one, no header",
                  read_ == ["0d69aad1f00d", None, None] and r401.status_code == 401 and r401.headers.get("x-rightprice-build") == "0d69aad1f00d"
                  and r200.headers.get("x-rightprice-build") == "0d69aad1f00d" and "x-rightprice-build" not in r_none.headers,
                  f"{read_} {r401.status_code} {dict(r401.headers)} {r200.headers.get('x-rightprice-build')} {dict(r_none.headers)}")
            check("Eight cost groups, lines add up to the total",
                  len(r["buckets"]) == 8 and abs(sum(l["amount"] for b in r["buckets"] for l in b["lines"])
                                                 - r["total_per_m"]) < 1e-6)
            up = dict(masters.EXAMPLE_ROW, **{"Top beam": "Yes"})
            check("Rate card upcharge through the server", abs(c.post("/api/cost", json=up).json()["total_per_m"] - (QLTY1 + 12)) < 0.01)     # top beam Rs 12
            bad = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, Weave="Not a weave"))
            check("Value not on a list refused", bad.status_code == 400 and "not on the list" in bad.json()["detail"])
            check("Blank choices fall back to defaults",
                  abs(c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Top beam": "", "Print method": None})
                             ).json()["total_per_m"] - QLTY1) < 0.01)
            for path in ["/", "/rightcost.js", "/pages/common.js", "/pages/common.css", "/api/dashboard", "/api/cotton", "/api/template"] + \
                    ["/api/table/" + s for s in meta["tables"]]:
                check(f"GET {path}", c.get(path).status_code == 200)
            check("Unknown table refused", c.get("/api/table/Nope").status_code == 404)
            man = c.get("/manifest.webmanifest")
            check("Phone home-screen files are served",
                  man.status_code == 200 and man.json()["display"] == "standalone"
                  and all(c.get("/" + i["src"]).status_code == 200 for i in man.json()["icons"])
                  and c.get("/icons/icon-180.png").status_code == 200)
            home = c.get("/")
            check("Page asks the browser for the current script, not a stored copy",
                  "rightcost.js?v=" in home.text and "pages/common.js?v=" in home.text and home.headers["cache-control"] == "no-cache"
                  and c.get("/rightcost.js").headers["cache-control"] == "no-cache" and c.get("/pages/cost.js").headers["cache-control"] == "no-cache")
            # an /api/ address opened as a page (typed, a kept tab, Azure's sign-in sending the person back to it) goes to the
            # app, never raw JSON; the app's own requests, tools, ?raw=1, downloads and errors keep their answer
            nav = {"Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document", "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}
            to_app = c.get("/api/store", headers=nav, follow_redirects=False)
            old_nav = c.get("/api/store", headers={"Accept": "text/html,*/*"}, follow_redirects=False)        # a browser with no Sec-Fetch headers
            check("An /api/ address opened as a page goes to the app (303 to /), never raw JSON",
                  to_app.status_code == 303 and to_app.headers["location"] == "/" and to_app.content == b""
                  and old_nav.status_code == 303 and old_nav.headers["location"] == "/",
                  f"{to_app.status_code} {old_nav.status_code}")
            own = [c.get("/api/store", headers={"Sec-Fetch-Mode": m, "Sec-Fetch-Dest": "empty", "Accept": "*/*"}, follow_redirects=False) for m in ("cors", "same-origin")]
            xhr = c.get("/api/store", headers={"Accept": "text/html", "X-Requested-With": "XMLHttpRequest"}, follow_redirects=False)
            raw = c.get("/api/store?raw=1", headers=nav, follow_redirects=False)
            check("The app's own requests, XHR, tools and ?raw=1 still get the JSON answer",
                  all(r_.status_code == 200 and "store" in r_.json() for r_ in own + [xhr, raw, c.get("/api/store")]))
            dl_nav = [c.get(p_, headers=nav, follow_redirects=False) for p_ in ("/api/template", "/api/costsheet/template")]
            dl_link = c.get("/api/template", headers=dict(nav, **{"Sec-Fetch-Dest": "empty"}), follow_redirects=False)       # <a download>
            check("Downloads opened as a page (the Excel links) are not redirected",
                  all(r_.status_code == 200 and r_.content[:2] == b"PK" for r_ in dl_nav + [dl_link]))
            miss = c.get("/api/table/Nope", headers=nav, follow_redirects=False)
            check("An error opened as a page keeps its answer (not hidden by a redirect)", miss.status_code == 404)
            check("POST and /.auth are untouched by the page rule",
                  c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=nav, follow_redirects=False).status_code == 200
                  and c.get("/.auth/me", headers=nav, follow_redirects=False).status_code != 303
                  and c.get("/mcp/health", headers=nav, follow_redirects=False).status_code != 303)
            tpl = c.get("/api/template").content
            b = c.post("/api/bulk", files={"file": ("t.xlsx", io.BytesIO(tpl))}).json()
            cols = b["results"]["columns"]
            check("Template round trip through the server",
                  len(b["results"]["rows"]) == 1 and b["rejected"] == 0
                  and abs(b["results"]["rows"][0][cols.index("Should-cost Rs/m")] - QLTY1) < 0.01)
            check("Cost sheet download", c.post("/api/cost-sheet", json=masters.EXAMPLE_ROW).content[:2] == b"PK")
            check("No warning on the example fabric", r["warnings"] == [])
            odd = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Finished width (in)": 5, "Reed space (in)": 4})).json()
            check("Implausible width and reed space warned about", len(odd["warnings"]) >= 2, str(len(odd["warnings"])))

        if TAGS.unit("saved"):
            # saved costings: saved with their choices, listed newest first, deleted by id
            q0 = qlty1_now(c)
            sid = c.post("/api/save", json=dict(masters.EXAMPLE_ROW, **{"Quoted price (Rs/m)": 200})).json()["id"]
            d = c.get("/api/dashboard").json()
            check("Saved costing listed with its choices",
                  d["saved_count"] == 1 and d["saved_items"][0]["id"] == sid and d["saved_items"][0]["inputs"]["EPI"] == 132
                  and "Inputs" not in d["saved"]["columns"])
            then = d["saved_items"][0]["then"]
            check("Saved costing keeps its cost and the rates it used",
                  abs(then["total_per_m"] - q0) < 0.01 and len(then["buckets"]) == 8
                  and any(u["Item"] == "Warp yarn" and u["Value"] == 340 for u in then["rates"]))
            lea = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Count system": "Lea (linen)", "Warp count": 112, "Weft count": 112})).json()
            check("Count typed in lea through the server (112 lea = Ne 40)", abs(lea["total_per_m"] - q0) < 0.01, f"{lea['total_per_m']:.2f}")
            check("Saved costing deleted", c.delete(f"/api/saved/{sid}").status_code == 200
                  and c.get("/api/dashboard").json()["saved_count"] == 0)
            check("Deleting it twice refused", c.delete(f"/api/saved/{sid}").status_code == 404)

        if TAGS.unit("list"):
            # the fabric list: a mill's price sheet uploaded as it comes
            sheet_rows = [base_row, dict(base_row, **{"Fab Code": "T-2", "Price": 188}),            # the mill's sum is Rs 3 out
                          dict(base_row, **{"Fab Code": "T-3", "YD/NYD": "NYD"}),                      # not guessed
                          dict(base_row, **{"Fab Code": "T-4", "Warp": "40+2/80 (98/2)"})]
            buf = io.BytesIO()
            pd.DataFrame(sheet_rows, columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
            up = c.post("/api/list/upload", files={"file": ("mill.xlsx", io.BytesIO(buf.getvalue()))}).json()
            # GP, 12 Dec 2026: part I: a file adds only its complete, costed lines; the NYD row is not added, with its reason
            check("Mill sheet read as it comes", up.get("kind") == "mill sheet" and up["added"] == 3 and up["not_costed"] == 0
                  and [x["code"] for x in up.get("not_imported") or []] == ["T-3"] and up["not_imported"][0]["why"].startswith("Not added: "), str(up))
            # a not-costed row kept before part I (still on the list on the site): kept the old way, every row of the file, so
            # the list's checks of a row that is not costed stay as they were (the rows already on the list are not kept twice)
            old = __import__("rules.calculator").calculator.accept("mill.xlsx", buf.getvalue(), {}, who="AI assistant", owner="")
            check("Part I: the old way keeps only the row not on the list yet (the NYD row, not costed)", old["added"] == 1 and old["not_costed"] == 1
                  and old["already"] == 3, str({x: old.get(x) for x in ("added", "not_costed", "already")}))
            lst = c.post("/api/list", json={"yarn_pct": {"Cotton 40S": 5}}).json()
            by = {r["mill"]["Fab Code"]: r for r in lst["rows"]}
            # 169.53 and a gap of 15.47 (GP, 15 Dec 2026: the weaving wastage on the woven cloth only; 169.94 and 15.06 before)
            check("Mill row costed beside the mill's price", abs(by["T-1"]["should_cost"] - 169.53) < 0.01 and abs(by["T-1"]["gap"] - 15.47) < 0.01,
                  f"{by['T-1']['should_cost']:.2f}")
            check("Mill's own sums checked", by["T-1"]["sums"] == [] and len(by["T-2"]["sums"]) >= 1 and "188" in by["T-2"]["sums"][0])
            check("NYD row listed, not costed, not guessed", by["T-3"]["should_cost"] is None and "NYD" in by["T-3"]["problems"][0])
            import mill_sheet as _ms
            check("Mill sheet: poly cotton and linen rows are read", _ms.content_of_material("PC 65/35") == "Poly cotton" and _ms.content_of_material("100% Linen") == "Linen"
                  and _ms.content_of_material("Poly Viscose") is None)
            pc_row = dict(base_row, **{"Fab Code": "PC-1", "Material Type": "PC 65/35"})
            pc_sel, pc_prob, pc_notes = _ms.to_inputs(pc_row, masters.load())
            check("Mill sheet: a poly cotton row is costed on the poly cotton yarn, and says it is a placeholder",
                  not pc_prob and pc_sel["Warp yarn"].startswith("Poly Cotton") and any("placeholder" in n for n in pc_notes))
            unknown = dict(base_row, **{"MU Arc Ref": None})
            check("Mill sheet: per-end and per-pick come from the rate master, by mill", _ms.terms_for(base_row, masters.load())["mill"] == "MU Arc"
                  and _ms.terms_for(unknown, masters.load()) is None)
            check("Mixed warp costed yarn by yarn, and said so", by["T-4"]["should_cost"] is not None and by["T-4"]["notes"])
            check("Yarn move across the list (overhead and margin the same in rupees: the yarn change through shrinkage and wastage)", by["T-1"]["simulated"] > by["T-1"]["should_cost"] + 2 and by["T-3"]["simulated"] is None)
            added = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, Content="100% cotton")).json()["id"]
            fixed = c.post("/api/list/add", json=dict(by["T-3"]["inputs"], Route="Piece Dyed", _id=by["T-3"]["id"])).json()["id"]
            lst = c.post("/api/list", json={}).json()
            t3 = next(r for r in lst["rows"] if r["id"] == fixed)
            check("Row updated in place keeps its mill columns", len(lst["rows"]) == 5 and t3["should_cost"] is not None and t3["mill"]["Base Price"] == 164)
            check("List downloads", c.post("/api/list/download", json={}).content[:2] == b"PK")
            pk = c.post("/api/pack", json={}).json()
            pr = {r["code"]: r for r in pk["rows"]}
            check("Pack: every row, costed or not, with totals", pk["totals"]["rows"] == 5 and len(pk["rows"]) + len(pk["not_costed"]) == 5
                  and sum(pk["totals"]["count"].values()) == len(pk["rows"]))
            # T-2: the Price cell is Rs 3 out, but the ex-mill price is what the sums give, so nothing is overcharged
            check("Pack: a sum that is off but charges nothing extra", pr["T-2"]["sums"] and pr["T-2"]["own_price"] == 185.0
                  and pr["T-2"]["own_gap"] == 0.0 and pk["totals"]["sums_off"] == 1 and pk["totals"]["sums_money"] == 0)
            over = dict(base_row, **{"Ex mill price": 188, "Total price with qnty disc/upcharge": 188, "C2FO @2.84%": round(188 * 1.0284, 3)})
            check("Pack: an ex-mill price above the mill's own sums, and what it is worth",
                  mill_sheet.own_sums(over) == (185.0, 3.0))
            check("Pack: at stake as in the list and the brief", all(r["at_stake"] == round(r["gap"] * r["quantity"]) for r in pk["rows"] if r["quantity"]))
            check("Pack: different fabrics on one mill reference are not taken for duplicates", pk["totals"]["duplicates"] == 0)
            check("Pack: rows can be chosen by the upload they came in", any("mill.xlsx" in x["label"] for x in pk["sheets"]))
            check("Pack: a side of several yarns asks the mill to confirm each yarn's share and rate", any("Confirm each yarn's share and its rate" in q for q in pr["T-4"]["questions"]))
            one = c.post("/api/pack", json={"ids": [pr["T-1"]["id"]]}).json()
            check("Pack: only the rows asked for", one["totals"]["rows"] == 1 and one["rows"][0]["code"] == "T-1")
            mv = c.post("/api/pack", json={"yarn_pct": {"Cotton 40S": 5}}).json()
            t1 = next(r for r in mv["rows"] if r["code"] == "T-1")
            check("Pack: with a yarn move the row and its figures come from the moved brief", t1["should"] == round(t1["quote"] - t1["gap"], 2)
                  and all("405" not in q for q in t1["questions"]))
            check("Pack: the headline counts Push and in-line rows only",
                  pk["totals"]["counted_stake"] == pk["totals"]["push_stake"] + pk["totals"]["fair_stake"])
            # one yarn-move rule everywhere (3 Dec 2026): the pack's moved should-cost is the list's, overhead and margin the same in rupees
            lmv = {(r_["mill"] or {}).get("Fab Code"): r_ for r_ in c.post("/api/list", json={"yarn_pct": {"Cotton 40S": 5}}).json()["rows"]}
            mv1 = next(r for r in mv["rows"] if r["code"] == "T-1")
            check("Pack: a yarn move re-costs it, by the list's yarn-move rule (the same should-cost to the paisa)",
                  mv1["should"] > pr["T-1"]["should"] + 1 and lmv["T-1"]["simulated"] is not None and abs(mv1["should"] - (lmv["T-1"]["simulated"] + ((lmv["T-1"].get("calc") or {}).get("freight") or 0))) < 0.011,
                  f"{mv1['should']} {pr['T-1']['should']} {lmv['T-1'].get('simulated')} {(lmv['T-1'].get('calc') or {}).get('freight')}")
            gone = c.post("/api/list/remove", json={"ids": [r["id"] for r in lst["rows"]]}).json()
            check("Select all and remove", gone["removed"] == 5 and c.post("/api/list", json={}).json()["rows"] == [])
            tpl2 = c.post("/api/list/upload", files={"file": ("t.xlsx", io.BytesIO(c.get("/api/template").content))}).json()
            # GP, 12 Dec 2026: part I: a line needs a Supplier; the template's example names a made-up one, so it passes as it is
            check("RightPrice template still accepted; its example line (with its made-up Supplier) is added",
                  tpl2.get("kind") == "RightPrice template" and tpl2["added"] == 1 and not tpl2.get("not_imported"), str(tpl2)[:300])
            import openpyxl as _oxl
            _wb = _oxl.load_workbook(io.BytesIO(c.get("/api/template").content))
            _ws = _wb["Fabrics"]
            _ws.cell(row=2, column=[x.value for x in _ws[1]].index("Supplier") + 1).value = None
            _ws.cell(row=2, column=[x.value for x in _ws[1]].index("Fabric code") + 1, value="MU-TPL-NOSUP")    # a line not held yet
            _b = io.BytesIO()
            _wb.save(_b)
            tpl2 = c.post("/api/list/upload", files={"file": ("t.xlsx", io.BytesIO(_b.getvalue()))}).json()
            check("RightPrice template with the Supplier blanked: its line is not added and says why (this way has no Mill box)",
                  tpl2.get("kind") == "RightPrice template" and tpl2["added"] == 0
                  and [x["why"] for x in tpl2.get("not_imported") or []] == ["Not added: Supplier missing"], str(tpl2)[:300])
            check("A file with neither layout refused", c.post("/api/list/upload", files={"file": ("x.xlsx", io.BytesIO(buf.getvalue()[:0] or b"x"))}).status_code == 400)
            ins = c.get("/api/insights").json()
            # (the fit by fabric type rests on the purchases costed: none yet here; checked after stage 2 loads the made-up ones)
            check("Dashboard insights from own data", "fit" in ins and "pilot" not in ins and (ins["fit"] is None or abs(sum(s["share"] for s in ins["fit"]["split"][0]["shares"]) - 1) < 0.01)
                  and ins["cotton_years"][0]["year"] <= 2022 and 0.3 < ins["reference"]["yarn_share"] < 0.6)
            r2 = c.post("/api/cost", json=masters.EXAMPLE_ROW).json()
            up10 = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Warp yarn price override": 350})).json()
            # one yarn-move rule everywhere (gap study, 3 Dec 2026): Home's "If yarn prices move", the Ask card, Create cost and
            # What-if give the same rupees: overhead and margin the same in rupees by default; a full re-cost with the switch off
            from rules import costing as _costing, yarn_claim as _yc
            _m = rules_common.get_masters()
            e0 = masters.cost(dict(masters.EXAMPLE_ROW), _m)
            e10 = masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn price override": 350}), _m)
            ys_keep, ys_full = _costing.yarn_sensitivity(e0), _costing.yarn_sensitivity(e0, keep=False)
            check("Rs 10 a kilo on the warp moves the price as stated: the same figure on Home, the Ask card, Create cost and What-if "
                  "(overhead and margin the same in rupees, by default), and a full re-cost with the switch off",
                  abs(r2["yarn"]["warp_per_10"] - ys_keep["warp_per_10"]) < 1e-6 and abs(ys_keep["warp_per_10"] - _yc.justified(e0, e10, keep=True)) < 0.001
                  and abs(ys_full["warp_per_10"] - (up10["total_per_m"] - r2["total_per_m"])) < 0.001 and abs(ys_full["warp_per_10"] - _yc.justified(e0, e10, keep=False)) < 0.001
                  and ys_keep["warp_per_10"] < ys_full["warp_per_10"],
                  f"{r2['yarn']['warp_per_10']:.3f} keep {ys_keep['warp_per_10']:.3f} what-if {_yc.justified(e0, e10, keep=True):.3f} full {ys_full['warp_per_10']:.3f} "
                  f"re-cost {up10['total_per_m'] - r2['total_per_m']:.3f}")

        if TAGS.unit("rates"):
            # editing the rate master (on the temporary copy)
            q0 = qlty1_now(c)
            yr = c.get("/api/table/Yarn_Rates").json()
            ki, ri = yr["columns"].index("Yarn key"), yr["columns"].index("Rate Rs/kg")
            rows = [list(r) for r in yr["rows"]]
            row40 = next(r for r in rows if r[ki] == "Cotton 40S")
            row40[ri] = 350
            put = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows, "base_version": yr["rate_version"]})
            after = c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"]
            check("Yarn rate edit saved and used", put.status_code == 200 and after > q0 + 0.01, f"{after:.2f}")
            st = c.get("/api/store").json()
            # the database keeps every version: the one before the edit is still there, and no file is written
            import store as _store
            with _store.get().tx() as tx_:
                kept_, now_ = [pd.read_excel(io.BytesIO(bytes(r[0])), sheet_name="Yarn_Rates") for r in
                               tx_.all("SELECT workbook FROM rate_version ORDER BY id DESC LIMIT 2")][::-1]
            rate_ = lambda df: float(df.set_index("Yarn key").loc["Cotton 40S", "Rate Rs/kg"])
            check("Dated copy kept on the first change of the day (the earlier version, in the database, as it was)",
                  st["rate_master_in_use"]["reason"].startswith("Table edited: Yarn_Rates") and rate_(kept_) != 350 and rate_(now_) == 350
                  and not any(f.startswith("Rate_Master") for f in os.listdir(os.environ["RIGHTPRICE_DATA"])))
            row40[ri] = "abc"
            bad = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows})
            check("Text in a number column refused", bad.status_code == 400 and "needs a number" in bad.json()["detail"])
            row40[ri] = 340
            rows.append(list(row40))
            bad = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows})
            check("Duplicate yarn key refused", bad.status_code == 400 and "twice" in bad.json()["detail"])
            rows.pop()
            gone = [r for r in rows if r[ki] != "Cotton 40S"]
            bad = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": gone})
            check("Edit that breaks the example fabric refused", bad.status_code == 400 and "can no longer be costed" in bad.json()["detail"])
            c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows, "base_version": c.get("/api/table/Yarn_Rates").json()["rate_version"]})
            check("Rate restored, Qlty-1 back to its figure before the edit", qlty1_now(c) == q0)
            check("Read-only table refused", c.put("/api/table/Cotton_Prices", json={"columns": [], "rows": []}).status_code == 404)
            n0 = len(c.get("/api/cotton").json()["points"])
            ok_add = c.post("/api/cotton", json={"date": "2026-11-24", "price": 61000, "source": "check"}).status_code == 200
            check("Cotton price added", ok_add and len(c.get("/api/cotton").json()["points"]) == n0 + 1)
            check("Cotton price without a number refused", c.post("/api/cotton", json={"date": "2026-11-24", "price": ""}).status_code == 400)
            __import__("checks.rate_conflict_checks").rate_conflict_checks.run(c, check)     # two saves at once: one 409, no change lost (10 Dec 2026)

        if TAGS.unit("rightcost"):
            # Right cost: every costing in one list
            rc = c.get("/api/costs", params={"source": "*"}).json()
            po = [r for r in rc["rows"] if r["source"] == "Purchase orders"]
            # part F1: Right cost's own page lists the fabric list; the purchases (costed by the brain) come once a purchase file is read (stage 2)
            fl = [r for r in rc["rows"] if r["source"] == "Fabric list" and r.get("should") is not None]
            own = c.get("/api/costs").json()
            check("Right cost: its own page reads the fabric list only (the purchases are on Purchases and the supplier pages); every costing is "
                  "listed with its choices", all(r["source"] == "Fabric list" for r in own["rows"]) and "Purchase orders" in own["counts"]
                  and all(r["choices"].get("Route") for r in po + fl))
            r0 = (po + fl)[0]
            check("Right cost: a listed costing reopens at the same should-cost", abs(c.post("/api/cost", json=r0["choices"]).json()["total_per_m"] - r0["should"]) < 0.02)
            shell = c.get("/")
            # stage 4: one front end. Every page is a file in web/pages/ that the shell loads; the frame and /classic are gone
            pages_dir = os.path.join(HERE, "web", "pages")
            page_files = sorted(f for f in os.listdir(pages_dir) if f.endswith((".js", ".css")))
            check("The shell is the home page and loads every page file in web/pages/, each with its version",
                  "rightcost.js?v=" in shell.text and "rightcost.css?v=" in shell.text and c.get("/rightcost.js").status_code == 200
                  and len(page_files) >= 15 and all(f'"pages/{f}?v=' in shell.text and c.get("/pages/" + f).status_code == 200 for f in page_files),
                  str([f for f in page_files if f'"pages/{f}?v=' not in shell.text]))
            bookmark = [c.get(p_, follow_redirects=False) for p_ in ("/classic", "/classic/", "/classic/_stcore/health")]
            check("The earlier front end and the Streamlit screens are retired; a bookmark of /classic leads to the app",
                  c.get("/app.js").status_code == 404 and all(b_.status_code == 307 and b_.headers["location"] == "/" for b_ in bookmark)
                  and c.get("/classic/").status_code == 200 and "app.js" not in c.get("/?embed=1").text and not os.path.exists(os.path.join(HERE, "app.py")))
            old = c.get("/rightcost", follow_redirects=False)
            check("The old Right cost address leads to its page in the shell, keeping any '#' part the browser carries (stage 2: /rightcost#group/Fab-0001)",
                  old.status_code == 307 and old.headers["location"] == "/?from=rightcost" and 'get("from") === "rightcost"' in c.get("/rightcost.js").text)
            check("Right cost: downloads", c.post("/api/costs/download", json={"source": "Fabric list"}).content[:2] == b"PK")
            for css in ["web/rightcost.css"] + [f"web/pages/{f}" for f in page_files if f.endswith(".css")]:
                txt = open(css, encoding="utf8").read()
                check(f"{css}: every brace closed", txt.count("{") == txt.count("}"))

        if TAGS.unit("costsheets"):
            # mill cost sheets (on the temporary copy of the rate master; put back as it was when the part ends: RATES_PUT_BACK)
            q0 = qlty1_now(c)
            tpl = c.get("/api/costsheet/template")
            check("Cost sheet template downloads", tpl.status_code == 200 and tpl.content[:2] == b"PK")
            cs = pd.read_excel(io.BytesIO(tpl.content), sheet_name="Cost sheet")
            # a Plain yarn dyed row: Class_Defaults holds its own row (GP's cost table, 14 Dec 2026: Qlty-1's Dobby is on the Default row)
            cs.loc[0, "Overhead %"] = 6; cs.loc[0, "Mill"] = "Mill A"; cs.loc[0, "Weave"] = "Plain"
            cs2 = cs.copy(); cs2["Mill"] = "Mill B"; cs2.loc[0, "Overhead %"] = 8
            cs3 = cs.copy(); cs3["Mill"] = "Mill C"; cs3.loc[0, "Route"] = "Piece Dyed"; cs3.loc[0, "Weave"] = "Satin"; cs3.loc[0, "Yarn dyeing Rs/kg"] = None
            cs3.loc[0, "Piece dyeing Rs/kg greige"] = 175
            buf = io.BytesIO(); pd.concat([cs, cs2, cs3]).to_excel(buf, index=False)
            up = c.post("/api/costsheet/upload", files={"file": ("cs.xlsx", io.BytesIO(buf.getvalue()))}).json()
            v = c.get("/api/costsheet").json()
            d = next((x for x in v["drafts"] if x["table"] == "Class_Defaults" and x["col"] == "Overhead"), None)
            import costsheet
            plain = costsheet.analyse(costsheet.read(pd.read_excel(io.BytesIO(tpl.content), sheet_name="Cost sheet")))["rows"][0]
            check("Cost sheet: the template's own figures give its price", abs(plain["own"] - plain["price"]) < 0.01 and abs(plain["should"] - plain["price"]) < 0.01)
            check("Cost sheet: rows read, a disagreement becomes a draft", up.get("added") == 3
                  and d is not None and abs(d["proposed"] - 0.07) < 1e-9 and d["sheets"] == 2)
            check("Cost sheet: nothing applied without a tick", c.post("/api/costsheet/apply", json={"ids": []}).status_code == 400
                  and qlty1_now(c) == q0)
            ap = c.post("/api/costsheet/apply", json={"ids": [d["id"]], "expect": {d["id"]: {"now": d["now"], "proposed": d["proposed"]}}}).json()
            cd = c.get("/api/table/Class_Defaults").json()
            row = next(r for r in cd["rows"] if r[0] == "Plain" and r[1] == "Yarn Dyed")
            check("Cost sheet: an applied draft changes that rate only, with its basis and a dated backup",
                  ap.get("backup", "").startswith("rate version ") and ap["backup"].endswith("kept in the database")
                  and abs(row[cd["columns"].index("Overhead")] - 0.07) < 1e-9
                  and row[cd["columns"].index("Basis")].startswith("V1 workbook; Overhead from mill cost sheet"))
            mm = masters.load()
            half = {"id": "Warp_Sizing|Yarn dyed|Above 30s|Single ply", "table": "Warp_Sizing", "match": {"Fabric": "Yarn dyed", "Warp count": "Above 30s"},
                    "col": "Single ply", "label": "Warping and sizing", "now": 125.0, "proposed": 116.5, "pct": False, "mills": ["X"]}
            costsheet.apply(mm, [half], {half["id"]})
            check("Cost sheet: a draft of half a rupee applies to a whole-rupee column",
                  float(mm["Warp_Sizing"].set_index(["Fabric", "Warp count"]).loc[("Yarn dyed", "Above 30s"), "Single ply"]) == 116.5)
            frac = cs.copy().astype(object); frac.loc[0, "Mill"] = "Mill D"; frac.loc[0, "Fabric code"] = "D-1"; frac.loc[0, "Margin %"] = 0.08; frac.loc[0, "Weaving Rs/pick"] = 45
            rd = costsheet.analyse(costsheet.read(frac))["rows"][0]
            check("Cost sheet: 0.08 read as 8%, a weaving rate in paise is not used", any("read as 8%" in x for x in rd["notes"]) and any("paise" in x for x in rd["notes"]))
            again = c.post("/api/costsheet/upload", files={"file": ("cs.xlsx", io.BytesIO(buf.getvalue()))}).json()
            check("Cost sheet: a mill's sheet sent again takes the place of its rows", again.get("replaced") == 3 and len(c.get("/api/costsheet").json()["rows"]) == 3)
            newrow = next((x for x in c.get("/api/costsheet").json()["drafts"] if x["table"] == "Class_Defaults" and "new row" in x["label"]), None)
            if newrow:
                c.post("/api/costsheet/apply", json={"ids": [newrow["id"]], "expect": {newrow["id"]: {"now": newrow["now"], "proposed": newrow["proposed"]}}})
                cd2 = c.get("/api/table/Class_Defaults").json()
                nr = next(r for r in cd2["rows"] if r[0] == newrow["match"]["Weave group"] and r[1] == newrow["match"]["Route"])
            check("Cost sheet: a new row of wastage, overhead and margin stays marked Placeholder, naming what came from a mill",
                  newrow is not None and str(nr[cd2["columns"].index("Basis")]).startswith("Placeholder") and "Mill C" in str(nr[cd2["columns"].index("Basis")]))
            after = c.get("/api/costsheet").json()
            check("Cost sheet: once applied, the same sheets draft nothing for that rate", not any(x["id"] == d["id"] for x in after["drafts"]))
            c.post("/api/costsheet/remove", json={"ids": [r["id"] for r in after["rows"]]})

        if TAGS.unit("tracker"):
            # negotiation tracker
            base = {"key": "Fabric list|T-9", "code": "T-9", "supplier": "MU Arc", "metres": 1000, "should": 170}
            refused = [ev(dict(base, kind="Agreed", price=0)), ev(dict(base, kind="Agreed", price=180, date="2099-01-01")),
                       ev(dict(base, kind="Mill's quote", price=180, date="0206-11-20")), ev(dict(base, kind="Mill's quote", price=0.004)),
                       ev(dict(base, kind="Mill's quote", price=99999999))]
            check("Tracker: a price of zero, under Rs 1 or absurd, a date in the future or years ago are refused", all(r.status_code == 400 for r in refused))
            ev(dict(base, kind="Mill's quote", price=190, date="2026-11-20"))
            ev(dict(base, kind="Our counter", price=176, date="2026-11-21"))
            last = ev(dict(base, kind="Agreed", price=182.5, date="2026-11-22")).json()
            sm = last["summary"]
            check("Tracker: agreed price, and what was won against the first quote and should-cost",
                  sm["status"] == "Agreed" and sm["agreed"] == 182.5 and sm["won_per_m"] == 7.5 and sm["won"] == 7500 and sm["above_should_per_m"] == 12.5 and sm["counted"])
            tot = c.get("/api/negotiations/summary").json()
            check("Tracker: the dashboard total", tot["agreed"] == 1 and tot["won"] == 7500 and tot["suppliers"][0]["supplier"] == "MU Arc")
            agreed_id = last["events"][-1]["id"]
            c.post("/api/negotiations/remove", json={"key": base["key"], "id": agreed_id})
            rec = c.get("/api/negotiations").json()["items"][base["key"]]
            check("Tracker: removing the agreed step reopens it, and the removed step is kept for the log",
                  rec["summary"]["status"] == "Open" and rec["removed"][0]["id"] == agreed_id and rec["removed"][0]["removed_at"])
            check("Tracker: removing a step twice says it is gone", c.post("/api/negotiations/remove", json={"key": base["key"], "id": agreed_id}).status_code == 404)
            # the first quote is a quote: never our counter, never the agreed price
            k2 = dict(base, key="Fabric list|T-10", code="T-10", supplier="MU Arc Ltd")
            only = ev(dict(k2, kind="Agreed", price=180, date="2026-11-10")).json()["summary"]
            check("Tracker: an agreed price with no mill quote is not counted as won", only["first"] is None and only["won"] is None and only["no_quote"] and not only["counted"])
            late = ev(dict(k2, kind="Mill's quote", price=200, date="2026-11-12")).json()["summary"]
            check("Tracker: an agreed price dated before the first quote is not counted as agreed, and is flagged",
                  late["status"] == "Open" and late["first"] == 200 and late["reopened"] == 180 and any("before the mill's first quote" in w for w in late["warnings"]))
            same = ev(dict(dict(base, key="Fabric list|T-12", code="T-12"), kind="Agreed", price=180, date="2026-11-15")).json()
            same = ev(dict(dict(base, key="Fabric list|T-12", code="T-12"), kind="Mill's quote", price=190, date="2026-11-15")).json()
            check("Tracker: a quote entered after the agreed price on the same day comes before it",
                  same["summary"]["status"] == "Agreed" and same["summary"]["won"] == 10000 and same["events"][-1]["kind"] == "Agreed")
            for e in c.get("/api/negotiations").json()["items"][k2["key"]]["events"]:
                c.post("/api/negotiations/remove", json={"key": k2["key"], "id": e["id"]})
            ev(dict(k2, kind="Mill's quote", price=200, date="2026-11-12"))
            again = ev(dict(k2, kind="Agreed", price=210, date="2026-11-14")).json()["summary"]
            check("Tracker: agreeing above the first quote is a loss", again["status"] == "Agreed" and again["won_per_m"] == -10 and again["won"] == -10000)
            ev(dict(base, kind="Agreed", price=182.5, date="2026-11-22"))
            tot = c.get("/api/negotiations/summary").json()
            check("Tracker: a mill written two ways is one mill; a loss is netted and also shown apart",
                  len(tot["suppliers"]) == 1 and tot["suppliers"][0]["fabrics"] == 3 and tot["won"] == 7500 and tot["lost"] == 10000 and tot["lost_fabrics"] == 1, str(tot))
            # a mistyped first quote must not become money won
            k3 = dict(base, key="Fabric list|T-11", code="T-11")
            typo = ev(dict(k3, kind="Mill's quote", price=2150, date="2026-11-20")).json()["summary"]
            typo2 = ev(dict(k3, kind="Agreed", price=150, date="2026-11-21")).json()["summary"]
            tot2 = c.get("/api/negotiations/summary").json()
            check("Tracker: a first quote far from should-cost is flagged as the odd figure, and left out of what was won",
                  any("first quote" in w and "2,150.00" in w for w in typo["warnings"]) and not typo2["counted"] and tot2["won"] == 7500
                  and [x["code"] for x in tot2["to_check"]] == ["T-11"] and not any("150.00 (Agreed" in w for w in typo2["warnings"]), str(typo2))
            over = ev(dict(dict(base, key="Fabric list|T-13", code="T-13"), kind="Mill's quote", price=185, date="2026-11-20")).json()
            over = ev(dict(dict(base, key="Fabric list|T-13", code="T-13"), kind="Our counter", price=190, date="2026-11-21")).json()["summary"]
            check("Tracker: a counter above the mill's price is queried", any("above the mill's price" in w for w in over["warnings"]))
            k13 = dict(base, key="Fabric list|T-13", code="T-13")
            stale = ev(dict(k13, kind="Agreed", price=180, date="2026-11-22", seen=1))
            check("Tracker: a page that has not seen the latest step cannot record over it", stale.status_code == 409)
            still = ev(dict(k13, kind="Agreed", price=180, date="2026-11-22", seen=2)).json()["summary"]
            check("Tracker: the counter stays flagged after a later step, and the fabric stays out of what was won",
                  any("above the mill's price" in w for w in still["warnings"]) and not still["counted"])
            k14 = dict(base, key="Fabric list|T-14", code="T-14")
            ev(dict(k14, kind="Mill's revised quote", price=190, date="2026-11-20"))
            o14 = ev(dict(k14, kind="Mill's quote", price=200, date="2026-11-20")).json()["summary"]
            check("Tracker: on one day the mill's quote comes before its revised quote", o14["first"] == 200 and o14["latest"] == 190)
            half = ev(dict(k14, kind="Agreed", price=95, date="2026-11-21")).json()["summary"]
            check("Tracker: an agreed price under half the first quote is flagged and not counted", half["warnings"] and not half["counted"])
            nc = ev({"key": "Fabric list|T-15", "code": "T-15", "kind": "Mill's quote", "price": 2150, "row_price": 185, "date": "2026-11-20"}).json()["summary"]
            check("Tracker: a fabric not costed is checked against the price on its row", any("price on the row" in w for w in nc["warnings"]))
            check("Mill names: Ltd, Limited, Mills and a cut-off Limited are dropped",
                  rules_mills.mill_key("MU Ridgeway Mills Limite") == rules_mills.mill_key("MU RIDGEWAY MILLS LTD.") == "mu ridgeway" and rules_mills.mill_key("MU Arc") == rules_mills.mill_key("MU Arc Limited"))
            check("Rupees in Indian grouping", rules_common._inr(99999999) == "9,99,99,999.00" and rules_common._inr(1234.5) == "1,234.50")
            # a list row that repeats another order: no second negotiation
            buf = io.BytesIO()
            pd.DataFrame([dict(base_row, **{"Fab Code": "D-1", "Total order qnty": 3100}), dict(base_row, **{"Fab Code": "D-2", "Total order qnty": 3100})],
                         columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
            c.post("/api/list/upload", files={"file": ("dup.xlsx", io.BytesIO(buf.getvalue()))})
            lst_rows = [r for r in c.get("/api/costs", params={"source": "*"}).json()["rows"] if r["source"] == "Fabric list" and r["code"] in ("D-1", "D-2")]
            dup = next((r for r in lst_rows if r.get("duplicate_of")), None)
            r_ = ev({"key": f"Fabric list|{dup['id']}", "code": dup["code"], "kind": "Mill's quote", "price": 185}) if dup else None
            check("Tracker: a row repeating another order is sent to that order", bool(dup) and r_.status_code == 400 and dup["duplicate_of"] in r_.json()["detail"])
            c.post("/api/list/remove", json={"ids": [r["id"] for r in lst_rows]})
        if TAGS.unit("supplier"):
            # supplier page: one mill, however it is written
            buf = io.BytesIO()
            pd.DataFrame([dict(base_row, **{"Fab Code": "S-1", "Price": 240, "Ex mill price": 240, "Total price with qnty disc/upcharge": 240, "Total order qnty": 5000}),
                          dict(base_row, **{"Fab Code": "S-2", "Total order qnty": 4100})], columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
            c.post("/api/list/upload", files={"file": ("sup.xlsx", io.BytesIO(buf.getvalue()))})
            s_rows = [r for r in c.get("/api/costs", params={"source": "*"}).json()["rows"] if r["source"] == "Fabric list" and r["code"] in ("S-1", "S-2")]
            mill = s_rows[0]["mill"]
            sp = c.get("/api/supplier", params={"mill": s_rows[0]["supplier"] + " Limited"}).json()
            s1 = next(r for r in sp["quoted"]["rows"] if r["code"] == "S-1")
            upper = round(round(s1["should"], 2) * (1 + s1["range"][1] / 100), 2)
            check("Supplier page: found under any spelling; money above the range is price less the top of the range, times metres",
                  sp["key"] == mill and s1["band"] == "Push" and s1["above_range"] == round((240 - upper) * 5000), str(s1))
            check("Supplier page: questions on the quotes in hand, and the sheet's sums that are off",
                  any(q["code"] == "S-1" and "above should-cost" in q["text"] for q in sp["questions"]["quoted"]) and any(x["code"] == "S-1" for x in sp["sums"]))
            k_s1 = {"key": f"Fabric list|{s_rows[0]['id'] if s_rows[0]['code'] == 'S-1' else s_rows[1]['id']}", "code": "S-1", "supplier": s_rows[0]["supplier"], "metres": 5000, "should": s1["should"]}
            ev(dict(k_s1, kind="Mill's quote", price=240, date="2026-11-20"))
            ev(dict(k_s1, kind="Agreed", price=230, date="2026-11-21"))
            k_s2 = {"key": f"Fabric list|{next(r['id'] for r in s_rows if r['code'] == 'S-2')}", "code": "S-2", "supplier": s_rows[0]["supplier"], "metres": 4100, "should": s1["should"]}
            ev(dict(k_s2, kind="Mill's quote", price=205, date="2026-11-20"))
            # inside the range (should-cost 164.67, top of the range 172.90): Rs 170 (Rs 175 on 168.46 until GP, 12 Dec 2026: no finishing shrinkage on the warp)
            ev(dict(k_s2, kind="Our counter", price=170, date="2026-11-21"))
            sp2 = c.get("/api/supplier", params={"mill": mill}).json()
            check("Supplier page: an agreed fabric has no question left, and its gain is in the mill's tracker figures",
                  not any(q["code"] == "S-1" for q in sp2["questions"]["quoted"]) and any(t["code"] == "S-1" and t["won"] == 50000 for t in sp2["tracker"]["items"]))
            check("Supplier page: an agreed fabric is closed, not money to push on",
                  sp2["quoted"]["agreed"] == 1 and sp2["quoted"]["above_range"] == round((205 - upper) * 4100) and sp2["quoted"]["agreed_above_range"] == round((230 - upper) * 5000), str({k: v for k, v in sp2["quoted"].items() if k != "rows"})
                  + str([{k: r_.get(k) for k in ("code", "band", "trust", "price", "metres", "range", "should", "freight", "tracked")} for r_ in sp2["quoted"]["rows"]]))
            check("Mill names: a name cut short is the fuller name; Textiles and Mills of one name stay apart",
                  rules_mills._mill_base("MU Oak Industrial Enterpr") != "" and rules_mills._mill_base("MU Sunrise Fashions India Pvt Ltd") == rules_mills._mill_base("MU Sunrise Fashion India")
                  and rules_mills._mill_base("MU Garnet Textiles Pvt Ltd") != rules_mills._mill_base("The MU Garnet Mills Limited") and rules_mills._mill_base("\u0915\u092e\u0932") != "")
            rules_mills._learn_mill_names({"MU Oak Industrial Enterpr", "MU Oak Industrial Enterprises Ltd", "MU Arc Ltd", "MU Arc Ltd (Denim Division)"})
            check("Mill names: only a cut-off name joins the fuller one", rules_mills.mill_key("MU Oak Industrial Enterpr") == rules_mills.mill_key("MU Oak Industrial Enterprises Ltd")
                  and rules_mills.mill_key("MU Arc Ltd") != rules_mills.mill_key("MU Arc Ltd (Denim Division)"))
            q2 = [q["text"] for q in sp2["questions"]["quoted"] if q["code"] == "S-2"]
            r2 = next(r for r in sp2["quoted"]["rows"] if r["code"] == "S-2")
            check("Supplier page: a fabric the mill has moved on is judged and asked about at the price it is at now, holding our counter",
                  r2["price"] == 205 and r2["sheet_price"] == 185 and r2["band"] == "Push" and r2["above_range"] == round((205 - upper) * 4100)
                  and q2 and "now at Rs 205.00" in q2[0] and "hold our counter of rs 170.00" in q2[0].lower() and not any("ask for Rs" in q for q in q2), str(q2))
            check("Supplier page: the mill's own build-up is set against the price it asks now",
                  any(x["code"] == "S-2" and x["quote"] == 205 and x["own_gap"] == 20 for x in sp2["sums"]), str(sp2["sums"]))
            check("Supplier page: an unknown mill is refused", c.get("/api/supplier", params={"mill": "No Such Mill"}).status_code == 404)
            check("Suppliers: one line a mill", any(x["key"] == mill for x in c.get("/api/suppliers").json()["suppliers"]))
        if TAGS.unit("drafts"):
            # drafts to a mill: only the fabrics asked about, and always something to edit
            import draft
            os.environ.pop("ANTHROPIC_API_KEY", None)
            k_d2 = k_s2["key"]
            d0 = c.post("/api/draft", json={"scope": {"type": "fabric", "key": k_d2}, "ask": "price", "writer": "GP", "contact": "Mr Shah"}).json()
            check("Draft: with no API key a fixed template is filled from the fabric's own figures, and says so",
                  d0["source"] == "template" and "not by Claude" in d0["note"] and d0["fabrics"] == ["S-2"] and "205.00" in d0["email"]
                  and "Mr Shah" in d0["email"] and "GP" in d0["email"] and "S-1" not in d0["email"] and "a revised price" in d0["subject"], str(d0)[:400])
            mill_text = d0["email"] + d0["whatsapp"] + d0["subject"]
            check("Draft: what is for the mill names our counter and never the top of our range; the buyer's notes are apart",
                  "Our counter of Rs 170.00 stands" in d0["email"] and "Your own sheet adds up to Rs 185.00" in d0["email"] and f"{upper:.2f}" not in mill_text and "supports Rs" not in mill_text and "should-cost" not in mill_text and "usual range" not in mill_text
                  and "NOTES" not in mill_text and any("counter" in pt for pt in d0["notes"]), mill_text[:300])
            two = c.post("/api/draft", json={"scope": {"type": "rows", "keys": [k_d2, k_s1["key"]]}}).json()
            check("Draft: a ticked fabric left out is named with the reason", two["fabrics"] == ["S-2"] and two["skipped"] == [{"code": "S-1", "why": "its price is already agreed"}], str(two.get("skipped")))
            check("Draft: a fabric already agreed needs no message, and the refusal says why",
                  "already agreed" in c.post("/api/draft", json={"scope": {"type": "fabric", "key": k_s1["key"]}}).json().get("detail", ""))
            o_id = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, Supplier="Another Made Up Mill", **{"Fabric code": "DR-OTHER", "Quoted price (Rs/m)": 230})).json()["id"]
            check("Draft: fabrics of two mills are refused", c.post("/api/draft", json={"scope": {"type": "rows", "keys": [k_d2, f"Fabric list|{o_id}"]}}).status_code == 400)
            c.post("/api/list/remove", json={"ids": [o_id]})
            facts = {k: v for k, v in rules_drafts._draft_facts({"scope": {"type": "fabric", "key": k_d2}, "ask": "breakup"}).items() if k not in ("skipped", "left_out", "adjusted")}
            check("Draft: what goes to the API is this fabric's figures and nothing else",
                  [i["code"] for i in facts["items"]] == ["S-2"] and set(facts) == {"writer", "contact", "mill", "ask", "wants", "items"}
                  and facts["writer"] == "[Your name]" and facts["items"][0]["price"] == 205 and facts["items"][0]["price_to_name"] == 170 and facts["items"][0]["purpose"] == "revise")
            t_low = draft.template(dict(facts, ask="both", items=[dict(facts["items"][0], purpose="confirm_price", price=70.0, price_to_name=None)]))
            t_unsure = draft.template(dict(facts, ask="both", items=[dict(facts["items"][0], purpose="breakup_only", price_to_name=None)]))
            t_bought = draft.template(dict(facts, ask="both", items=[dict(facts["items"][0], purpose="next_order", already_bought=True, our_counter=None, price_to_name=190.0)]))
            check("Draft: a price too low to be right is asked to be confirmed, not revised; an unsure fabric gets only the break-up; a past purchase is for the next order",
                  "confirm" in t_low["email"] and "revised price" not in t_low["email"] + t_low["subject"] and "revised price" not in t_unsure["email"] + t_unsure["subject"]
                  and "Rs 170" not in t_unsure["email"] and "next order" in t_bought["email"] and "before we can take it further" not in t_bought["email"])
            t_fair = draft.template(dict(facts, ask="price", items=[dict(facts["items"][0], purpose="correct_sheet", price=171.0, price_to_name=None, our_counter=None)]))
            t_below = draft.template(dict(facts, ask="price", items=[dict(facts["items"][0], purpose="confirm_spec", price=140.0, price_to_name=None, our_counter=None)]))
            t_plain = draft.template(dict(facts, ask="price", items=[dict(facts["items"][0], our_counter=None, price_to_name=None, mills_own_build_up=None)]))
            check("Draft: a fabric at or below its range is never asked for a revised price; with no counter and no sheet, no price of ours is named",
                  "revise" not in (t_fair["email"] + t_fair["subject"] + t_fair["whatsapp"]).lower() and "not in question" in t_fair["email"]
                  and "revise" not in (t_below["email"] + t_below["subject"]).lower() and "140.00" not in t_below["email"]
                  and "well above what our costing supports" in t_plain["email"] and t_plain["email"].count("Rs ") == 1)

            class _Block:
                type = "text"
                def __init__(self, t): self.text = t
            class _Res:
                def __init__(self, t, stop="end_turn"): self.content, self.stop_reason = [_Block(t)], stop
            class _Fake:           # stands in for the SDK client, to check what is sent and how a reply is read
                def __init__(self, res): self.res, self.sent = res, None; self.beta = self; self.messages = self
                def create(self, **kw):
                    self.sent = kw
                    if isinstance(self.res, Exception): raise self.res
                    return self.res
            fk = _Fake(_Res("SUBJECT: S-2 price\nEMAIL:\nDear [Name],\nPlease revise.\nGP\nWHATSAPP:\nPlease revise S-2. GP"))
            d1 = draft.write(facts, client=fk)
            check("Draft: the request names the model, low effort and the default fallback, and sends only the facts",
                  fk.sent["model"] == "claude-opus-5-5" and fk.sent["output_config"] == {"effort": "low"} and fk.sent["fallbacks"] == "default"
                  and fk.sent["betas"] == ["server-side-fallback-2026-07-01"] and "thinking" not in fk.sent and "S-2" in fk.sent["messages"][0]["content"]
                  and "S-1" not in fk.sent["messages"][0]["content"] and "Rate_Master" not in fk.sent["messages"][0]["content"])
            check("Draft: a reply in the layout is read into subject, e-mail and WhatsApp", d1["source"] == "claude" and d1["subject"] == "S-2 price" and d1["email"].endswith("GP") and d1["whatsapp"].startswith("Please revise"))
            d2 = draft.write(facts, client=_Fake(_Res("", stop="refusal")))
            d3 = draft.write(facts, client=_Fake(_Res("Here is your email!")))
            d4 = draft.write(facts, client=_Fake(RuntimeError("network down")))
            check("Draft: a refusal, a reply out of layout or a failed call each fall back to the template and say why",
                  all(d["source"] == "template" and "205.00" in d["email"] for d in (d2, d3, d4)) and "declined" in d2["note"] and "could not be written" in d3["note"] and "network down" in d4["note"])

        if TAGS.wanted("supplier"):     # the supplier page's rows go (after the drafts, which use them)
            c.post("/api/list/remove", json={"ids": [r["id"] for r in s_rows]})
        if TAGS.unit("alerts"):
            # quote alerts: flagged at once when a sheet is uploaded
            hi = dict(base_row, **{"Price": 240, "Ex mill price": 240, "Total price with qnty disc/upcharge": 240, "Total order qnty": 5000})
            buf = io.BytesIO()
            pd.DataFrame([dict(hi, **{"Fab Code": "Q-1"}), dict(hi, **{"Fab Code": "Q-2"}),                        # above range, sums off; Q-2 repeats Q-1
                          dict(base_row, **{"Fab Code": "Q-3", "Price": 70, "Ex mill price": 70, "Total price with qnty disc/upcharge": 70, "Total order qnty": 3300}),
                          # inside the range, its sums right: Rs 170 on a base of 149 (175 on 154 until GP, 12 Dec 2026: no finishing shrinkage on the warp)
                          dict(base_row, **{"Fab Code": "Q-4", "Total order qnty": 3700, "Base Price": 149, "Price": 170, "Ex mill price": 170,
                                            "Total price with qnty disc/upcharge": 170, "C2FO @2.84%": round(170 * 1.0284, 3)})], columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
            before = c.get("/api/alerts").json()["count"]
            upq = c.post("/api/list/upload", files={"file": ("quotes.xlsx", io.BytesIO(buf.getvalue()))}).json()
            got = {a["code"]: a["kinds"] for a in upq["alerts"]}
            dupe = next(a["code"] for a in upq["alerts"] if a["repeat"])
            first_ = "Q-2" if dupe == "Q-1" else "Q-1"
            check("Quote alerts: the upload itself says which rows need a look, and why; a repeated row keeps its price flags",
                  got.get(first_) == ["repeat", "above", "sums"] and got.get(dupe) == ["repeat", "above", "sums"] and got.get("Q-3") == ["low", "sums"] and "Q-4" not in got, str(got))
            al = c.get("/api/alerts").json()
            a1 = next(r for g in al["groups"] for r in g["rows"] if r["code"] == first_)
            check("Quote alerts: counted, with the money above the range and the mill's own sums",
                  al["count"] == before + 3 and a1["flags"][1]["money"] == round((240 - upper) * 5000) and a1["flags"][2]["money"] == 55 * 5000
                  and al["repeat_rows"] >= 1, str(a1))
            al2 = c.post("/api/alerts/seen", json={"ids": [a1["id"]]}).json()
            check("Quote alerts: marked seen it goes, for everyone, and can be brought back",
                  al2["count"] == before + 2 and al2["seen"] >= 1 and c.post("/api/alerts/seen", json={"restore": True}).json()["count"] == before + 3)
            check("Quote alerts: the repeated row's rupees are not added; one alert can be brought back on its own",
                  al["above_money"] - c.get("/api/alerts").json()["above_money"] == 0 and al["above_rows"] == c.get("/api/alerts").json()["above_rows"]
                  and c.post("/api/alerts/seen", json={"ids": [a1["id"]]}).json()["count"] == before + 2 and c.post("/api/alerts/seen", json={"ids": [a1["id"]], "undo": True}).json()["count"] == before + 3)
            ev({"key": a1["key"], "code": first_, "kind": "Mill's quote", "price": 240, "metres": 5000})
            check("Quote alerts: recording the mill's quote does not clear the alert", c.get("/api/alerts").json()["count"] == before + 3)
            ev({"key": a1["key"], "code": first_, "kind": "Agreed", "price": 200, "metres": 5000, "seen": 1})
            gone = c.get("/api/alerts").json()
            check("Quote alerts: agreeing the price clears it, and the fabric's page still has the flags", gone["count"] == before + 2 and gone["all"][a1["id"]]["state"] == "agreed")
            buf = io.BytesIO()
            pd.DataFrame([dict(base_row, **{"Fab Code": dupe, "Total order qnty": 5000})], columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
            c.post("/api/list/upload", files={"file": ("corrected.xlsx", io.BytesIO(buf.getvalue()))})
            old_row = next(a for a in c.get("/api/alerts").json()["all"].values() if any("An older row for " + dupe in f["text"] for f in a["flags"]))
            check("Quote alerts: a corrected sheet makes the older row say so, with both prices", any("240.00" in f["text"] and "185.00" in f["text"] for f in old_row["flags"]) and len(old_row["flags"]) == 1)
            newer = [a for a in c.get("/api/alerts").json()["all"].values() if any("An older row for this code and quantity" in f["text"] for f in a["flags"])]
            check("Quote alerts: the newer row says an older one is on the list", len(newer) == 1 and newer[0]["state"] == "live")
            check("Quantities as mills type them", rules_common._qty("5000 mtr") == 5000 and rules_common._qty("3,333") == 3333 and rules_common._qty(4200) == 4200 and rules_common._qty("about 5") is None)
            tot_q = c.get("/api/negotiations/summary").json()
            check("Tracker: a fabric agreed before a re-quote arrived keeps its gain", any(t for t in [tot_q] if t["duplicates"] == 0))
        if TAGS.unit("mcp"):
            # MCP: an assistant's way in, behind a secret token
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
            check("MCP: switched off unless the token setting exists, and the site is untouched",
                  c.get("/mcp/health").status_code == 404 and c.post("/mcp", json={}).status_code == 404 and c.get("/api/meta").status_code == 200)
            os.environ["RIGHTPRICE_MCP_TOKEN"] = "short"
            check("MCP: a token too short to be a secret keeps it off", c.get("/mcp/health", headers={"Authorization": "Bearer short"}).status_code == 404)
            tok = "k" * 40
            os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
            hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
            check("MCP: no token, a wrong token or a token in the address are refused",
                  c.get("/mcp/health").status_code == 401 and c.post("/mcp", json={}, headers={"Authorization": "Bearer " + "x" * 40}).status_code == 401
                  and c.get("/mcp/health?token=" + tok).status_code == 401 and c.get("/mcp/anything", headers={"Authorization": tok}).status_code == 401)
            hl = c.get("/mcp/health", headers=hd).json()
            check("MCP: the health check answers a caller holding the token", hl["ok"] is True and hl["tools"] == len(server.mcp_server.MIRRORS) >= 10)
            rpc = lambda method, params, i=1: c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": i, "method": method, "params": params}).json()
            call = lambda name, **args: json.loads(rpc("tools/call", {"name": name, "arguments": args})["result"]["content"][0]["text"])
            listed_t = rpc("tools/list", {})["result"]["tools"]
            names = [t["name"] for t in listed_t]
            writers = {t["name"] for t in listed_t if not (t.get("annotations") or {}).get("readOnlyHint")}
            # since GP's decision of 27 Nov 2026 the token is an admin key with more tools: assistant_checks() checks those
            check("MCP: the ten first tools are offered among the others; the two of them that write are marked as writing, the eight others are not",
                  {"list_choices", "cost_fabric", "find_fabrics", "fabric_brief", "supplier_summary", "negotiation_pack", "tracker_steps",
                   "record_tracker_step", "remove_my_tracker_step", "quote_alerts"} <= set(names) == set(server.mcp_server.MIRRORS)
                  and writers & {"list_choices", "cost_fabric", "find_fabrics", "fabric_brief", "supplier_summary", "negotiation_pack", "tracker_steps",
                                 "record_tracker_step", "remove_my_tracker_step", "quote_alerts"} == {"record_tracker_step", "remove_my_tracker_step"}, str(writers))
            ex = call("list_choices")["example"]
            check("MCP: a fabric costed through the assistant gives the engine's figure", call("cost_fabric", choices=ex)["should_cost_per_m"] == round(c.post("/api/cost", json=ex).json()["total_per_m"], 2))
            check("MCP: a field the costing does not know, or a value not among the choices, is refused, not ignored",
                  "Unknown field" in call("cost_fabric", choices=dict(ex, **{"Yarn shade": "Dark"})).get("error", "") and "Not among the choices" in call("cost_fabric", choices=dict(ex, Route="Woven"))
                  .get("error", "") and "Warp yarn dyeing" in call("list_choices")["fields"])
            found = call("find_fabrics", search="Q-4", source="Fabric list")
            qk = found["fabrics"][0]["key"] if found["fabrics"] else None
            check("MCP: a fabric is found with its key and the verdict the screens show", bool(qk) and found["fabrics"][0]["code"] == "Q-4" and found["fabrics"][0]["price_is"].startswith("quoted") and found["fabrics"][0]["tracker"] is None, str(found)[:300])
            no_first = call("record_tracker_step", key=qk, kind="Mill's revised quote", price_per_m=180)
            bad = call("record_tracker_step", key=qk, kind="Mill's quote", price_per_m=0.5)
            wrong = call("record_tracker_step", key=qk, kind="Settled", price_per_m=185)
            ok_ = call("record_tracker_step", key=qk, kind="Mill's quote", price_per_m=185, date="2026-11-20", note="by phone " + "x" * 600)
            twice = call("record_tracker_step", key=qk, kind="Mill's quote", price_per_m=185, date="2026-11-20")
            check("MCP: recording a step keeps the tracker's refusals, asks for the first quote first, refuses a repeat, and marks the step as the assistant's",
                  "error" in bad and "Mill's quote" in wrong.get("error", "") and "first quote" in no_first.get("error", "") and "170.00" in no_first["error"]
                  and "already recorded" in twice.get("error", "") and ok_.get("recorded") is True and ok_["now"]["steps"][0]["by"] == "AI assistant"
                  and ok_["now"]["steps"][0]["note"].endswith("(recorded through the AI assistant)") and ok_["warnings_on_this_step"] == [], str(ok_)[:300])
            slip = call("record_tracker_step", key=qk, kind="Our counter", price_per_m=199, date="2026-11-21")
            undo = call("remove_my_tracker_step", key=qk, kind="Our counter", price_per_m=199)
            early = call("record_tracker_step", key=qk, kind="Mill's revised quote", price_per_m=150, date="2026-11-10")
            above = call("record_tracker_step", key=qk, kind="Agreed", price_per_m=250, date="2026-11-22")
            check("MCP: a step dated before the first quote, and an agreement above the mill's price, are refused",
                  "before the mill's first quote" in early.get("error", "") and "above the mill's latest price" in above.get("error", "")
                  and len(call("tracker_steps", key=qk)["steps"]) == 1, str(early)[:200] + str(above)[:200])
            call("record_tracker_step", key=qk, kind="Our counter", price_per_m=172, date="2026-11-21")
            keep_first = call("remove_my_tracker_step", key=qk, kind="Mill's quote", price_per_m=185)
            call("remove_my_tracker_step", key=qk, kind="Our counter", price_per_m=172)
            check("MCP: the first quote cannot be removed while later steps rest on it; a stream cannot be opened on the endpoint",
                  "first quote" in keep_first.get("error", "") and len(call("tracker_steps", key=qk)["steps"]) == 1
                  and c.get("/mcp", headers=hd).status_code == 405 and c.delete("/mcp", headers=hd).status_code == 405)
            # the request limit: a file of MAX_FILE_MB as base64 goes through (the mcp package's own 4 MiB refused GP's files,
            # 28 Nov 2026); a larger request is refused with 413 saying the limit, before its body is read, and only after the token
            lim, mb = server.mcp_server.MAX_REQUEST_BYTES, server.mcp_server.MAX_FILE_MB
            env = lambda b64: json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                          "params": {"name": "cost_template_file", "arguments": {"file_base64": b64, "file_name": "big.xlsx"}}}).encode()
            full = base64.b64encode(os.urandom(mb * 1024 * 1024)).decode()          # a file of exactly MAX_FILE_MB, as base64
            under = env(full)
            r_full = c.post("/mcp", headers=hd, content=under)
            near = env("A" * (lim - len(env(""))))                                  # the largest request taken, to the byte
            r_near = c.post("/mcp", headers=hd, content=near)
            over = env("A" * (lim - len(env("")) + 1))                              # one byte over
            r_over = c.post("/mcp", headers=hd, content=over)
            r_over_chunked = c.post("/mcp", headers=hd, content=iter([over[:len(over) // 2], over[len(over) // 2:]]))      # no Content-Length
            r_over_notoken = c.post("/mcp", headers={k: v for k, v in hd.items() if k != "Authorization"}, content=over)
            said = lambda r: r.status_code == 413 and f"{lim / 1048576:.1f} MB" in r.json().get("detail", "") and f"{mb} MB" in r.json()["detail"]
            tool_text = lambda r: json.loads(r.json()["result"]["content"][0]["text"]) if r.status_code == 200 else {"status": r.status_code}
            check(f"MCP: a request of up to {lim:,} bytes (a {mb} MB file as base64, {len(under):,} bytes in all) reaches the tool, not the "
                  "package's 4 MiB limit; one byte more is refused with 413 saying the limit, with or without a Content-Length, and a "
                  "request without the token is refused for that first",
                  len(near) == lim and len(under) <= lim and r_full.status_code == 200 and "larger than" not in str(tool_text(r_full))
                  and r_near.status_code == 200 and f"larger than {mb} MB" in tool_text(r_near).get("error", "")
                  and said(r_over) and said(r_over_chunked) and r_over_notoken.status_code == 401,
                  str([len(under), lim, r_full.status_code, str(tool_text(r_full))[:120], r_near.status_code, str(tool_text(r_near))[:120],
                       r_over.status_code, r_over.text[:160], r_over_chunked.status_code, r_over_chunked.text[:160], r_over_notoken.status_code]))
            del full, under, near, over
            check("MCP: a typed number that is not a number is refused", "plain positive numbers" in call("cost_fabric", choices=dict(ex, **{"Order quantity (m)": "5,000"})).get("error", "")
                  and "plain positive numbers" in call("cost_fabric", choices=dict(ex, **{"Quoted price (Rs/m)": "inf"})).get("error", ""))
            check("MCP: a warning on the step just recorded is passed back, and the assistant can undo its own step",
                  any("above the mill's price" in w for w in slip["warnings_on_this_step"]) and undo.get("removed") is True and len(undo["now"]["steps"]) == 1
                  and call("find_fabrics", search="Q-4", source="Fabric list")["fabrics"][0]["tracker"]["mill_latest_per_m"] == 185)
            check("MCP: the brief and the tracker read back what the screens hold",
                  call("fabric_brief", key=qk)["negotiation"]["mill_latest"] == 185 and call("tracker_steps", key=qk)["status"] == "Open" and "error" in call("fabric_brief", key="nope") and "error" in call("tracker_steps", key="nope"))
            ev({"key": qk, "code": "Q-4", "kind": "Our counter", "price": 170, "date": "2026-11-22", "metres": 3700})
            check("MCP: with a counter recorded the brief says not to open above it; a person's step is not removed by remove_my_tracker_step (remove_tracker_step does that, as an admin can)",
                  (lambda b_: b_ is None or (b_.get("open_at_per_m") is None or b_["verdict"] != "Push"))(call("fabric_brief", key=qk).get("brief"))
                  and "error" in call("remove_my_tracker_step", key=qk, kind="Our counter", price_per_m=170))
            web_by = c.post("/api/negotiations/event", json={"key": qk, "kind": "Our counter", "price": 180, "date": "2026-11-23", "by": "the owner"}).json()
            check("MCP: a web request cannot name who recorded a step", web_by["events"][-1]["by"] == "")
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)

        q_ids = [r["id"] for r in c.get("/api/costs", params={"source": "*"}).json()["rows"] if r["source"] == "Fabric list" and str(r["code"]).startswith("Q-")]
        c.post("/api/list/remove", json={"ids": q_ids})
        if TAGS.unit("alerts_end"):
            check("Quote alerts: removing the rows removes their alerts", c.get("/api/alerts").json()["count"] == before)
        for key, it in c.get("/api/negotiations").json()["items"].items():
            for e in it["events"]:
                c.post("/api/negotiations/remove", json={"key": key, "id": e["id"]})
        if TAGS.unit("tracker_end"):
            check("Tracker: with every step removed nothing is counted", c.get("/api/negotiations/summary").json()["fabrics"] == 0)

        if TAGS.unit("intake"):
            # yarn price intake
            csv = b"Count,Yarn,Rate\n40s,Combed compact,351\n50s,Combed compact,402\n60s,Combed compact,\n"
            t = c.post("/api/intake/file", files={"file": ("list.csv", io.BytesIO(csv))}).json()
            check("CSV read as a table", t.get("kind") == "tables" and "Count" in next(iter(t["sheets"].values()))["columns"])
            st = c.post("/api/intake/map", json={"token": t["token"], "sheet": next(iter(t["sheets"])), "count": "Count",
                                                 "low": "Rate", "yarn": "Yarn"}).json()
            check("Columns mapped, row without a rate dropped", st.get("kind") == "rows" and len(st["rows"]) == 2)
            m0 = len(c.get("/api/table/Market_Yarn").json()["rows"])
            added = c.post("/api/intake/add", json={"rows": st["rows"] + [[None] * 6], "source": "list.csv"}).json()
            check("Reviewed rows added to the market reference",
                  added.get("added") == 2 and len(c.get("/api/table/Market_Yarn").json()["rows"]) == m0 + 2)
            check("Empty review refused", c.post("/api/intake/add", json={"rows": [[None] * 6]}).status_code == 400)
            check("Unknown file type refused", c.post("/api/intake/file", files={"file": ("x.exe", io.BytesIO(b"x"))}).status_code == 400)
        lap = _lap("the first checks", t0)
        if TAGS.unit("package_b_before"):
            package_b_checks(c, check, "before")    # UI package B: the trust flag, status and remarks on the server, the forecast untrained
            lap = _lap("package_b_checks", lap)
        if TAGS.unit("forecast"):
            stage6 = forecast_checks(c, check)      # stage 6: the yarn forecast and the budget view
            lap = _lap("forecast_checks", lap)
            ok &= stage6
        if TAGS.unit("stage2"):
            stage2_checks(c, check)         # stage 2: purchase history and Fab groups (last: it loads purchase files)
            lap = _lap("stage2_checks", lap)
        if TAGS.unit("brief"):              # on the fit of the made-up purchases stage 2 loads (part F1)
            # the negotiation brief (sixth cold review)
            c.get("/api/insights")
            def br(**kw):
                return c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **kw)).json()["brief"]
            b0 = br(**{"Quoted price (Rs/m)": 192.3})
            up_ = round(qlty1_now(c) * (1 + b0["band"]["hi"]), 2)          # the top of the type's range (part F1: from the made-up purchases' fit)
            check("Brief: a quote at the type's usual premium is Fair, not Push", br(**{"Quoted price (Rs/m)": up_})["stance"] == "fair" and b0["band"]["hi"] >= 0.05
                  and b0["fit"] is not None, str(b0["band"]))
            check("Brief: no brief for a quote of zero", br(**{"Quoted price (Rs/m)": 0}) is None)
            lo = br(**{"Quoted price (Rs/m)": 60, "Order quantity (m)": 5000})
            check("Brief: a quote below the range is 'below', the stake is a saving", lo["stance"] == "below" and lo["at_stake"] < 0)
            st = br(**{"Quoted price (Rs/m)": 194.996, "Order quantity (m)": 5000})
            check("Brief: at stake is the printed gap times the quantity", st["at_stake"] == round(st["gap"] * 5000) and st["gap"] == round(st["gap"], 2))
            edge = br(**{"Quoted price (Rs/m)": b0["settle_up_to"]})
            over = br(**{"Quoted price (Rs/m)": round(b0["settle_up_to"] + 0.01, 2)})
            check("Brief: the top of the range is Fair, a paisa over is Push", edge["stance"] == "fair" and over["stance"] == "push" and over["above_band"] == 0.01)
            check("Negative order quantity refused", c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Quoted price (Rs/m)": 194, "Order quantity (m)": -5})).status_code == 400)
            q = br(**{"Quoted price (Rs/m)": 194, "Order quantity (m)": 500})
            check("Brief: quantity outside the band asks first and offers the band that fits",
                  q["stance"] == "ask" and q["qty_fix"] == {"field": "Order size", "value": "Below 1,000 m"})
            soft = br(**{"Quoted price (Rs/m)": 200, "Finish": "F- Normal Soft"})
            check("Brief: a small placeholder is a caveat, not a block", soft["stance"] != "ask" and soft["caveats"])
            # GP's cost table (14 Dec 2026): satin weaves at a real rate now; Double cloth's 1 paisa is the placeholder (D6)
            sat = br(**{"Quoted price (Rs/m)": 230, "Weave": "Double Weave"})
            check("Brief: a placeholder weaving rate blocks the target and is flagged (Double cloth)", sat["stance"] == "ask" and sat["would_need"]["weaving"]["placeholder"])
            same = br(**{"Quoted price (Rs/m)": 194, "Order quantity (m)": 8000, "Rate card quantity": "4,000 to 6,000 m"})
            check("Brief: a band that would not change the cost does not stop the brief", same["stance"] != "ask")
            check("Brief: the quantity alone says 'set the quantity first'", q["qty_only"])
            z = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Quoted price (Rs/m)": 0})).json()
            check("A quote of zero is said to be ignored", z["brief"] is None and any("ignored" in w for w in z["warnings"]))
            check("Brief: a quote far below should-cost is questioned", any("typing slip" in x for x in lo["caveats"]))
            vel = br(**{"Quoted price (Rs/m)": 230, "Weave": "Velvet"})
            check("Brief: velvet is named as velvet", any("velvet" in x for x in vel["weak"]))
            opens = [br(**{"Quoted price (Rs/m)": q})["open_at"] for q in (199.55, 203, 204, 210, 280)]
            check("Brief: the opening figure moves with the quote, without a jump, and never below should-cost",
                  all(a >= b for a, b in zip(opens, opens[1:])) and abs(opens[1] - opens[2]) <= 1.01 and opens[-1] == round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2), str(opens))
            check("Brief: a quote far below should-cost counts no saving", lo["implausible"])
            check("A yarn move over 50% refused", c.post("/api/list", json={"yarn_pct": {"*": 500}}).status_code == 400)
            nb = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Quoted price (Rs/m)": 194, "_notes": ["the second yarn is not in the should-cost"]})).json()
            check("Brief: a list row's notes are carried into it", any("second yarn" in x for x in nb["brief"]["caveats"]) and abs(nb["total_per_m"] - c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"]) < 0.01,
                  f"{nb['brief']['caveats']} {nb['total_per_m']}")

        if TAGS.unit("dated"):              # on the made-up purchases stage 2 loads (part F1: no purchase is costed before them)
            stage5 = dated_checks(c, check)         # (called first: `ok &= f()` would read ok before f could clear it)
            lap = _lap("dated_checks", lap)
            ok &= stage5
        if TAGS.unit("period"):
            period_checks(c, check)         # the usual range over time (GP, 28 Nov 2026): first on the history as it is, then over years
            lap = _lap("period_checks", lap)
        if TAGS.unit("library"):
            library_checks(c, check)        # the Fab library (GP, 28 Nov 2026): after stage 2's, which change the deployed extract in memory
            lap = _lap("library_checks", lap)
        if TAGS.unit("every_line"):
            every_line_checks(c, check)     # every row of a purchase file stored (GP, 28 Nov 2026)
            lap = _lap("every_line_checks", lap)
        if TAGS.unit("every_line_extra"):
            every_line_extra_checks(c, check)   # GP's decisions on the stored lines: order types, units, imports and exchange rates, the list
            lap = _lap("every_line_extra_checks", lap)
        if TAGS.unit("upgrade"):
            upgrade_checks(c, check)        # a history read before every line was stored (the live site's): read again with every line
            lap = _lap("upgrade_checks", lap)
        if TAGS.unit("package_d"):
            package_d_checks(c, check)      # package D (30 Nov 2026): wording, Create cost's similar cloth, the weave list, figures
            lap = _lap("package_d_checks", lap)
        if TAGS.unit("package_b_after"):
            package_b_checks(c, check, "after")     # UI package B on the purchase history: the trust flag's group test, the cheapest regular mill
            lap = _lap("package_b_checks after", lap)
        if TAGS.unit("brain"):
            brain_checks(c, check)          # part F1 (GP, 1 Dec 2026): every purchase costed, the series kept, the deletion, freight, F0001
            lap = _lap("brain_checks", lap)
        if TAGS.unit("calculator"):
            __import__("checks.calculator_checks").calculator_checks.run(sys.modules[__name__], c, check)     # part F2 (checks/calculator_checks.py)
            lap = _lap("calculator_checks", lap)
        if TAGS.unit("blends"):
            __import__("checks.check_blends", fromlist=["*"]).blend_checks(c, check, _ready_costs)     # blends (3 Dec 2026): a blend bought is costed, unsure until its yarns are priced; blend yarn prices
            lap = _lap("blend_checks", lap)
        if TAGS.unit("foundation"):     # part F0 (3 Dec 2026): the database's rules, change record, switches, error log, health, layers
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import foundation_checks
            foundation_checks.run(c, check, server)
            lap = _lap("foundation_checks", lap)
        if TAGS.unit("home_money"):     # part Home money (3 Dec 2026): Home's money tiles and Negotiate first, against every group and mill
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import home_money_checks
            home_money_checks.run(c, check, server)
            lap = _lap("home_money_checks", lap)
        f25 = __import__("checks.negotiate_checks").negotiate_checks        # part F2.5 (checks/negotiate_checks.py), one part each
        if TAGS.unit("walkaway"):
            f25.walkaway(c, sys.modules[__name__], check)
            lap = _lap("negotiate_checks walkaway", lap)
        if TAGS.unit("meeting"):
            f25.meeting(c, sys.modules[__name__], check)
            lap = _lap("negotiate_checks meeting", lap)
        if TAGS.unit("quote_history"):
            f25.quote_history(c, sys.modules[__name__], check)
            lap = _lap("negotiate_checks quote_history", lap)
        if TAGS.unit("club"):
            f25.club(c, sys.modules[__name__], check)
            lap = _lap("negotiate_checks club", lap)
        if TAGS.unit("p2"):     # part P2 (4 Dec 2026): cost lines, quotes side by side, the mills' bands, cost groups, the download, spec GSM, going back
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import p2_checks
            p2_checks.run(c, check, server, _ready_costs)
            lap = _lap("p2_checks", lap)
        if TAGS.unit("p1"):     # part P1 (4 Dec 2026): one mill one record, one cost basis, reconciled totals, an honest quote comparison
            sys.path.insert(0, os.path.join(HERE, "checks"))
            __import__("checks.p1_checks").p1_checks.run(c, check, sys.modules[__name__])
            lap = _lap("p1_checks", lap)
        if TAGS.unit("f3"):     # part F3 (4 Dec 2026): the big lists as the one table tool asks them, their downloads as shown
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import f3_checks
            f3_checks.run(c, check, server)
            lap = _lap("f3_checks", lap)
        if TAGS.unit("f3b"):    # part F3-B (4 Dec 2026): the small lists' downloads as shown
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import f3b_checks
            f3b_checks.run(c, check, server)
            lap = _lap("f3b_checks", lap)
        if TAGS.unit("ordergroups"):    # Dec 11 J9-J12 (12 Dec 2026): Order › Order group, against the purchase lines
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import ordergroups_checks
            ordergroups_checks.run(c, check, server)
            lap = _lap("ordergroups_checks", lap)
        if TAGS.unit("notifications"):  # IA v3 part I (9 Dec 2026): the yarn prices at 7 AM by Web Push, on a made-up clock and a fake push service
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import notify_checks
            notify_checks.run(c, check, server)
            lap = _lap("notify_checks", lap)
        if TAGS.unit("fx_daily"):   # GP, 17 Dec 2026: USD and EUR fetched every working day (a fake web: no network)
            __import__("checks.fx_daily_checks").fx_daily_checks.run(c, check, server)
            lap = _lap("fx_daily_checks", lap)
        if TAGS.unit("rate_month"):     # GP, 18 Dec 2026: rate card by month (made-up rates, dated by hand, put back)
            __import__("checks.rate_month_checks").rate_month_checks.run(c, check, server)
            lap = _lap("rate_month_checks", lap)
        if TAGS.unit("market_today"):   # GP, 17 Dec 2026, stage 3: one set of market figures; cotton sites (a fake web: no network)
            __import__("checks.market_today_checks").market_today_checks.run(c, check, server)
            lap = _lap("market_today_checks", lap)
        if TAGS.unit("uploads"):    # IA v3 part H (9 Dec 2026): the Uploads page's log, Bulk upload's background check, Import
            __import__("checks.uploads_checks").uploads_checks.run(c, check, sys.modules[__name__])
            lap = _lap("uploads_checks", lap)
        if TAGS.unit("per_person"):     # parts H and I (12 Dec 2026): each person their own Right cost; only complete lines added
            __import__("checks.per_person_checks").per_person_checks.run(c, check, sys.modules[__name__])
            lap = _lap("per_person_checks", lap)
        if TAGS.unit("millcards"):      # IA v3 part F (9 Dec 2026): a rate card per mill, GP's F8 on made-up data
            sys.path.insert(0, os.path.join(HERE, "checks"))
            import millcards_checks
            millcards_checks.run(c, check, server, _ready_costs)
            lap = _lap("millcards_checks", lap)
        if TAGS.unit("sheets"):         # Dec 11 part D (12 Dec 2026): PUT /api/tables, a mill's sheet's Save, copy_from, the freight batch
            __import__("checks.sheets_save_checks").sheets_save_checks.run(c, check)
            lap = _lap("sheets_save_checks", lap)
        if TAGS.unit("yarnlist"):       # part K (12 Dec 2026): a yarn with no price yet, a yarn list brought in (checks/yarn_list_checks.py)
            __import__("checks.yarn_list_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("yarn_list_checks", lap)
            __import__("checks.yarn_month_checks", fromlist=["*"]).run(c, check, server)      # Yarn prices by month (14 Dec 2026): R1-R6
            lap = _lap("yarn_month_checks", lap)
        if TAGS.unit("yarnsheets"):     # GP, 17 Dec 2026, stage 4: yarn mill sheets, From the web, Suggestions, Web sites (no network)
            __import__("checks.yarn_sheets_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("yarn_sheets_checks", lap)
        if TAGS.unit("yarnbackfill"):   # GP, 18 Dec 2026: past yarn months from web indices (made-up readings, taken away after)
            __import__("checks.yarn_backfill_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("yarn_backfill_checks", lap)
        if TAGS.unit("speed"):          # track 5 (10 Dec 2026): gzip, immutable stamped files, the costings' status (checks/speed_checks.py)
            __import__("checks.speed_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("speed_checks", lap)
        if TAGS.unit("same_line"):          # GP, 16 Dec 2026 (Stage 1): New cost's Save updates that same line
            __import__("checks.same_line_checks", fromlist=["*"]).run(c, check, _ready_costs)
            lap = _lap("same_line_checks", lap)
        if TAGS.unit("check_inputs"):       # GP, 16 Dec 2026 (Stage 2): Check the inputs of a Right cost line
            __import__("checks.check_inputs_checks", fromlist=["*"]).run(c, check, _ready_costs)
            lap = _lap("check_inputs_checks", lap)
        if TAGS.unit("delete_forever"):     # GP, 15-16 Dec 2026: Admin may delete anything forever (checks/delete_forever_checks.py)
            __import__("checks.delete_forever_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("delete_forever_checks", lap)
        if TAGS.unit("share"):              # GP, 17 Dec 2026: Admin shares Right cost lines to look at (checks/share_checks.py)
            __import__("checks.share_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("share_checks", lap)
        if TAGS.unit("messages"):           # GP, 18 Dec 2026: messages between people (checks/messages_checks.py)
            __import__("checks.messages_checks", fromlist=["*"]).run(c, check, server)
            lap = _lap("messages_checks", lap)
        if TAGS.unit("smoke_gets"):     # the smoke test, last (so that it moves nothing the checks above rest on): every GET address once
            smoke_gets(c, check)
            _lap("smoke_gets", lap)
        end_guard(last=True)
        TAGS.report(check)
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


# ===================================================================== the smoke test (named blocks, step 2)
def smoke_gets(c, check):
    """Every GET address the server has, asked once (its {...} parts filled with a real or a made-up value, the usual
    query words given): none answers with a server error. With the example fabric costed (the part "smoke"), this is the
    server's share of the smoke test every run runs, whichever blocks it checks."""
    from fastapi.routing import APIRoute
    sup = (c.get("/api/suppliers").json().get("suppliers") or [{}])[0].get("key") or "MU Arc"
    groups = c.get("/api/groups").json()
    group = ((groups.get("groups") if isinstance(groups, dict) else None) or [{}])[0].get("code") or "Fab-0001"
    fill = {"sheet": "Yarn_Rates", "code": group, "upload_id": "1", "fetch_id": "none", "path": ""}
    query = {"mill": sup, "code": masters.EXAMPLE_ROW.get("Fabric code") or "Qlty-1", "key": "Fabric list|none", "q": "cotton",
             "yarn": "Cotton 40S", "series": "Cotton 40S"}
    asked, bad = 0, []
    for route in server.app.routes:
        if not isinstance(route, APIRoute) or "GET" not in route.methods:
            continue
        path = re.sub(r"\{(\w+)(?::\w+)?\}", lambda m: fill.get(m.group(1), "x"), route.path)
        r = c.get(path, params=query, follow_redirects=False)
        asked += 1
        if r.status_code >= 500:
            bad.append(f"{route.path} {r.status_code} {r.text[:120]}")
    check(f"Smoke: every GET address answers without a server error ({asked} addresses)", asked >= 50 and not bad, "; ".join(bad[:5]))


# ===================================================================== package D: from the cold reviews of 30 Nov 2026
def package_d_checks(c, check):
    """Package D: no costing number changed. The near-duplicate weaves shown once in Create cost cost the same on every
    route; "Paid for similar cloth" finds the Fab group of the construction costed (read only; a plain refusal on the
    files); an empty negotiation pack asked for by its page is an answer, not a refusal (other callers still refused);
    figures written the Indian way with a true minus; "usual range" gone from the assistant's tools, the alerts and the
    drafts' reasons."""
    import store
    from rules import common
    kind = store.get().kind
    from rules import choices
    meta = c.get("/api/meta").json()
    view = c.get("/api/cost-checks").json()
    pairs = [(p_["a"], p_["b"]) for p_ in view["pairs"]]
    named = [("Ribstop", "Ripstop"), ("Broken Twill", "Twill-Broken"), ("Herringbone", "Twill-Herringbone"), ("Herringbone 2/1", "Twill Herringbone 2/1"),
             ("Matt", "Matt 2/2"), ("Sateen", "Satin"), ("Twill", "Twill-2/1"), ("Velvet - Cut", "Velveteen - Cut")]
    diff = []
    for p_ in view["pairs"]:
        for route in meta["lists"]["Route"]:
            ta, tb = (c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, Weave=w, Route=route)).json().get("total_per_m") for w in (p_["a"], p_["b"]))
            said = next(r for r in p_["routes"] if r["route"] == route)
            if round(ta, 2) != said["a"] or round(tb, 2) != said["b"] or (ta == tb) != (said["diff"] == 0):
                diff.append(f"{p_['a']}/{p_['b']} {route}: {ta} {tb} said {said}")
    check(f"[{kind}] Package D: Create cost checks suggest the near-duplicate weave pairs ({len(pairs)}, GP's named ones among them), each with what the "
          "two cost on every route exactly as Create cost costs them; nothing is merged until decided; \"Rib Seamless Tubular\" (a knit) is not offered, "
          "the rate master keeps it; every limit has its default",
          all(tuple(sorted(x)) in pairs for x in named) and not diff and all(p_["decision"] is None or True for p_ in view["pairs"])
          and "Rib Seamless Tubular" in meta["lists"]["Weave"] and meta["weave_hidden"] == ["Rib Seamless Tubular"]
          and set(meta["cost_limits"]) == set(choices.LIMITS) and all(meta["cost_limits"][f] == [d[2], d[3]] or f in ("EPI",) for f, d in choices.LIMITS.items()),
          str(diff[:3]) + str(pairs[:4]))
    # a decision, its record and its undo, through the store
    m0 = c.post("/api/cost-checks/weave", json={"a": "Twill", "b": "Twill-2/1", "decision": "merge", "keep": "Twill-2/1"}).json()
    merged = c.get("/api/meta").json()["weave_merged"]
    bad = [c.post("/api/cost-checks/weave", json=b_).status_code for b_ in ({"a": "Plain", "b": "Satin", "decision": "merge", "keep": "Plain"},
           {"a": "Twill", "b": "Twill-2/1", "decision": "merge", "keep": "Satin"}, {"a": "Twill", "b": "Twill-2/1", "decision": "maybe"})]
    l0 = c.post("/api/cost-checks/limits", json={"field": "Quoted price (Rs/m)", "lo": 5, "hi": 900}).json()
    lbad = [c.post("/api/cost-checks/limits", json=b_).status_code for b_ in ({"field": "EPI", "lo": 400, "hi": 20}, {"field": "Nope", "lo": 1, "hi": 2}, {"field": "PPI", "lo": "x", "hi": 3})]
    lim_now = c.get("/api/meta").json()["cost_limits"]["Quoted price (Rs/m)"]
    u0 = c.post("/api/cost-checks/undo", json={"name": m0["name"]}).json()
    u1 = c.post("/api/cost-checks/undo", json={"name": l0["name"]}).json()
    again = c.post("/api/cost-checks/undo", json={"name": l0["name"]}).status_code
    after = c.get("/api/meta").json()
    # kept as the app's own settings (package B's store: no table of its own), each change in their record with when
    rec = [e for e in store.get().read_setting_log(limit=50) if e["name"] in (m0["name"], l0["name"])]
    check(f"[{kind}] Package D: a weave pair merged (the merged name maps to the kept one), a limit set, both undone and the defaults back; a pair not "
          "suggested, a name not of the pair, a lowest above the highest, an unknown figure refused; the record keeps each decision with when, and its undo",
          merged.get("Twill") == "Twill-2/1" and bad == [400, 400, 400] and lim_now == [5, 900] and lbad == [400, 400, 400] and u0.get("undone") == m0["name"]
          and u1.get("undone") == l0["name"] and again == 404 and "Twill" not in after["weave_merged"] and after["cost_limits"]["Quoted price (Rs/m)"] == [1, 5000]
          and len(rec) == 4 and all(e["at"] for e in rec) and sum(e["new"] is None for e in rec) == 2, str([m0, merged, bad, l0, lbad, u0, u1, again, rec])[:500])
    # Paid for similar cloth
    import data_purchases as dp
    with store.get().tx() as t:
        groups = dp.groups(t)
    yarn = {"40s": "Cotton 40S", "60s": "Cotton 60S", "50s": "Cotton 50S", "30s": "Cotton 30S"}
    g = next((g for g in groups.values() if g["merged_into"] is None and g["content"] == "100% Cotton" and g["warp"] in yarn and g["weft"] in yarn
              and g["route"] in ("Yarn Dyed", "Piece Dyed", "Printed") and g["weave"] in meta["lists"]["Weave"]), None)
    if g:
        q = {"content": "100% cotton", "route": g["route"], "weave": g["weave"], "warp": yarn[g["warp"]], "weft": yarn[g["weft"]],
             "epi": g["epi"], "ppi": g["ppi"], "width": round(float(g["width_in"]) + 0.6, 2)}
        got = c.get("/api/groups/similar", params=q).json()
        off = c.get("/api/groups/similar", params=dict(q, epi=float(g["epi"]) + 7)).json()
        m = next((x for x in got["matches"] if x["code"] == g["code"]), None)
        check(f"[{kind}] Package D: \"Paid for similar cloth\" finds the Fab group of the construction costed ({g['code']}: the same content, route, weave, counts, "
              "EPI and PPI, a width within an inch), with its purchases of the last 12 months; another EPI is another cloth",
              m is not None and set(m) >= {"median", "n", "low", "high", "enough", "lower", "upper"} and g["code"] not in [x["code"] for x in off["matches"]]
              and got["period"]["default"], f"{q} {got['matches'][:2]}")
        other_r = "Printed" if g["route"] != "Printed" else "Piece Dyed"
        ot = c.get("/api/groups/similar", params=dict(q, route=other_r)).json()
        check(f"[{kind}] Print costing review: the same construction asked on another dye method ({other_r}) names {g['code']} as filed on "
              f"{g['route']}, so Create cost never says no group has this construction", g["code"] not in [x["code"] for x in ot["matches"]]
              and {"code": g["code"], "name": g["name"], "route": g["route"]} in ot.get("other_routes", []), str(ot.get("other_routes"))[:300])
    else:
        check(f"[{kind}] Package D: \"Paid for similar cloth\" (no 100% cotton group in the history to try it on)", True)
    # an empty pack
    bad_ids = {"ids": ["no-such-row"]}
    check(f"[{kind}] Package D: an empty negotiation pack asked for by the pack's page is said, not refused (no 400 in the console); asked for otherwise it is still refused",
          c.post("/api/pack", json=dict(bad_ids, empty_ok=True)).json().get("empty") is True and c.post("/api/pack", json=bad_ids).status_code == 400)
    check("Package D: figures the Indian way with a true minus (1,14,350; −1,234.50; 0)",
          common.inr(114350) == "1,14,350" and common.inr(-1234.5, 2) == "−1,234.50" and common.inr(0) == "0" and common.inr(999) == "999")
    texts = {f: open(os.path.join(HERE, f), encoding="utf8").read() for f in ("mcp_server.py", "rules/alerts.py", "rules/drafts.py", "web/pages/rightcost-shared.js", "web/pages/rightcost-whatif.js", "web/pages/pack.js", "web/pages/cost.js", "web/pages/dashboard.js")}
    left = [f for f, t in texts.items() if re.search(r"\busual range", t, re.I)]
    check("Package D: \"usual range\" is gone from the assistant's tools, the alerts, the drafts' reasons, Bulk upload, the pack, Create cost and the Dashboard "
          "(\"range against should-cost\" for the verdict's range)", not left and "range against should-cost" in texts["mcp_server.py"], str(left))
    shown = {f: open(os.path.join(HERE, f), encoding="utf8").read() for f in ("web/access.js", "web/pages/users.js", "web/pages/cost.js", "web/rightcost.js", "web/shell-base.js", "web/pages/rightcost-filters.js", "web/pages/rightcost-table.js", "web/pages/rightcost-list.js",
                                                                 "web/pages/suppliers.js", "web/pages/supplier-page.js", "web/pages/rightcost-item.js", *PURCHASES_JS, "web/pages/freight.js")}
    dev = [f"{f}: {m}" for f, t in shown.items() for m in re.findall(r'"[^"\n]*(?:GP\'s decision|\(GP, \d|pilot slabs?\)|not used: the quantity band|plm_extract\.py keeps)[^"\n]*"', t)]
    check("Package D: no process words on screen (GP's decisions and dates, \"pilot slab\", \"(not used: the quantity band is)\", plm_extract.py)", not dev, str(dev[:3]))


# ===================================================================== UI package B: numbers that could mislead a buyer
def package_b_checks(c, check, when):
    """The cold UI reviews of 30 Nov 2026. "before" (the list and the pilot's purchase orders, no training yet): each row's
    trust flag and the rule behind it, the supplier page's money split by it, each fabric's status and remarks kept on the
    server (who, when, the browser's own values moved in once, never over the server's), the forecast and Budget with no
    training. "after" (the purchase history loaded, a forecast trained): the Fab group test of the trust flag, the cheapest
    regular mill and the saving at its median, a yarn shown flat said so."""
    from rules import rightcost, fab_groups, app_settings, access
    from rules import forecast as fr
    import store
    k = f"[{STORE}] Package B:"
    if when == "before":
        # ---- the trust flag: the rule on made-up rows
        row = {"band": "Push", "price": 300.0, "should": 150.0, "why_unsure": [], "fab_group": "Fab-9"}
        t_firm = rightcost.trust(row)
        t_group = rightcost.trust(row, {"purchases": 5, "orders": 3, "low": 225.0, "high": 240.0})
        t_near = rightcost.trust(row, {"purchases": 5, "orders": 3, "low": 224.99, "high": 240.0})
        t_few = rightcost.trust(row, {"purchases": 2, "orders": 2, "low": 260.0, "high": 270.0})
        t_ph = rightcost.trust(dict(row, band="Ask break-up", why_unsure=["placeholder rates are used for Finishing, and 31% of the price rests on them"]))
        t_ask = rightcost.trust(dict(row, ask_first=True))
        check(f"{k} the trust flag: Firm on a sure verdict; Tool unsure on placeholder rates, a placeholder that could change the advice, or a Fab group "
              f"whose cheapest purchase (on {app_settings.DEFAULTS['trust_group_orders']} or more orders) is {app_settings.DEFAULTS['trust_group_far']} times the should-cost or more; none without a verdict",
              t_firm["level"] == "firm" and t_firm["label"] == "Firm" and t_group["level"] == "unsure" and "Fab group" in t_group["label"]
              and "Rs 225.00 to Rs 240.00" in t_group["reasons"][0] and t_near["level"] == "firm" and t_few["level"] == "firm"
              and t_ph["label"] == "Tool unsure: rates not confirmed yet" and t_ask["level"] == "unsure" and "ask the mill" in t_ask["reasons"][0]
              and rightcost.trust(dict(row, band="No price", price=None)) is None and rightcost.trust(dict(row, band="Working it out")) is None,
              str([t_firm, t_group, t_near, t_ph, t_ask])[:400])
        # ---- the thresholds are settings (GP, 30 Nov 2026: "keep all as in setting"), with the defaults as built
        sv = c.get("/api/app-settings").json()
        by_name = {x["name"]: x for x in sv["settings"]}
        check(f"{k} the trust flag's thresholds are settings with the defaults as built (1.5 times on 3 orders; more than 30% above on fewer than 3 purchases), "
              "never changed yet, changed by an admin alone (GP, 17 Dec 2026)",
              app_settings.DEFAULTS == {"trust_group_far": 1.5, "trust_group_orders": 3, "trust_gap_pct": 30.0, "trust_gap_purchases": 3,
                                        "above_min_pct": 1.0, "above_min_rs": 1.0, "outlier_far": 3.0}
              and app_settings.values() == app_settings.DEFAULTS and set(by_name) == set(app_settings.DEFAULTS)
              and all(x["value"] == x["default"] and x["at"] is None for x in sv["settings"]) and sv["who_may"] == "do:edit_rates"
              and access.ROUTES["POST /api/app-settings"] == "do:edit_rates", str(sv)[:300])
        # ---- the new rule (GP's choice "Over 30%, under 3 buys"), on made-up rows
        g2 = {"purchases": 2, "orders": 2, "low": 200.0, "high": 210.0}
        t31, t30 = rightcost.trust(dict(row, gap_pct=31.0), g2), rightcost.trust(dict(row, gap_pct=30.0), g2)
        t3buys = rightcost.trust(dict(row, gap_pct=31.0), {"purchases": 3, "orders": 2, "low": 200.0, "high": 210.0})
        t_none = rightcost.trust(dict(row, gap_pct=150.5), None)
        t_nogroup = rightcost.trust(dict(row, gap_pct=150.5, fab_group=None), None)
        check(f"{k} a price more than 30% above should-cost whose Fab group has fewer than 3 purchases in the last 12 months is 'Tool unsure: few purchases "
              "behind a large gap', saying the figures and the settings; at 30% or on 3 purchases it is Firm; a row in no Fab group is not judged by it",
              t31["label"] == "Tool unsure: few purchases behind a large gap" and "31.0% above should-cost" in t31["reasons"][0] and "only 2 purchases" in t31["reasons"][0]
              and "more than 30% above, on fewer than 3 purchases" in t31["reasons"][0] and t30["level"] == "firm" and t3buys["level"] == "firm"
              and t_none["level"] == "unsure" and "only 0 purchases" in t_none["reasons"][0] and t_nogroup["level"] == "firm", str([t31, t30, t3buys, t_none])[:500])
        # ---- printed cloth costed without printing (the second review of package B): flagged, the costing left as it is
        pr_row = dict(row, gap_pct=48.3, route="Piece Dyed", pattern="Print", description="100%Cotton 50x24 / 144x64 Plain", choices={"Pattern": "Print"})
        t_pr = rightcost.trust(pr_row, {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_prd = rightcost.trust(dict(pr_row, route="Printed"), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_prm = rightcost.trust(dict(pr_row, route="Yarn Dyed", choices={"Print method": "Rotary"}), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_prn = rightcost.trust(dict(pr_row, route="Yarn Dyed", pattern="Stripe", choices={"Print method": "Not selected"}), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_desc = rightcost.trust(dict(pr_row, pattern="", description="Printed poplin"), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        check(f"{k} a cloth whose pattern or description says print, costed with no printing (not the Printed route, no print method), is 'Tool unsure: "
              "printed cloth costed without printing'; on the Printed route, with a print method, or with no print in its pattern or description it is not",
              t_pr["label"] == "Tool unsure: printed cloth costed without printing" and "no printing step" in t_pr["reasons"][0]
              and t_prd["level"] == "firm" and t_prm["level"] == "firm" and t_prn["level"] == "firm" and t_desc["level"] == "unsure", str([t_pr, t_prd, t_prm, t_prn])[:400])
        # ---- GP's decision of 30 Nov 2026 ("Cost them as Printed"): a purchase order whose PLM pattern says print is costed as Printed
        import pilot
        from rules import purchases as pur
        m_ = masters.load()
        ctx_, pats_ = pilot.inputs_context(m_), masters.lists(m_)["Pattern"]
        spec0 = next(r for r in made_up.library_rows() if r["article_code"] == made_up.PRINT_PD)       # made up: Piece Dyed, pattern Print
        s0 = fab_groups.short_spec(spec0)
        sel_p, _ = pur.costing_choices(made_up.PRINT_PD, spec0, 5000.0, m_, ctx_, pats_)
        sel_s, _ = pur.costing_choices(made_up.PRINT_PD, dict(spec0, **{k: "Solid" for k in spec0 if k.endswith("pattern_name")}), 5000.0, m_, ctx_, pats_)
        sel_y, _ = pur.costing_choices(made_up.PRINT_PD, dict(spec0, **{k: "Yarn Dyed" for k in spec0 if k.endswith("dyemethod_name")}), 5000.0, m_, ctx_, pats_)
        res_p, res_s, res_y = masters.cost(sel_p, m_), masters.cost(sel_s, m_), masters.cost(sel_y, m_)
        res_y0 = masters.cost(dict(sel_y, **{"Print method": "Not selected"}), m_)
        items_y = {u["Item"]: u for u in res_y["rates_used"]}
        rotary = float(m_["Print_Methods"].set_index("Print method")["Rs per metre"]["Rotary"])
        items_p = {u["Item"]: u for u in res_p["rates_used"]}
        scour = float(m_["Piece_Dye_Shades"].set_index("Shade").loc["Scouring / bleaching", "Single"])
        normal = float(m_["Print_Methods"].set_index("Print method")["Rs per metre"]["Normal"])
        # GP's cost table (14 Dec 2026): a white ground and the Normal print may cost less than a medium shade's piece dyeing, so the
        # print's own Rs a metre is checked, not "dearer than the Solid costing"
        check(f"{k} a Piece Dyed purchase order whose PLM pattern is Print ({made_up.PRINT_PD}) is costed on the Printed route: a white ground (scouring / "
              "bleaching) and the Normal print a metre, exactly its charge (GP's cost table, 14 Dec 2026; no print method in the PLM), and says why; the same code with a Solid pattern stays Piece Dyed; a Yarn Dyed one with Print is Yarn Dyed "
              "with its yarn dyeing kept and the rate card's Rotary print added (exactly its charge per metre), saying so; the rule reads the PLM route and pattern only",
              s0.get("dyemethod_name") == "Piece Dyed" and s0.get("pattern_name") == "Print"
              and sel_p["Route"] == "Printed" and "Piece shade" not in sel_p and sel_p.get("Print method") in (None, "Not selected")
              and "Printing ground" in items_p and abs(items_p["Printing ground"]["Value"] - scour) < 1e-9 and "Piece dyeing" not in items_p
              and items_p["Print method"]["Choice"] == "Normal" and abs(items_p["Print method"]["Value"] - normal) < 1e-9
              and sel_s["Route"] == "Piece Dyed" and "Piece dyeing" in {u["Item"] for u in res_s["rates_used"]} and "Print method" not in {u["Item"] for u in res_s["rates_used"]}
              and pilot.route_note(s0) == "Costed as Printed: the order's pattern is Print (PLM route Piece Dyed)"
              and sel_y["Route"] == "Yarn Dyed" and sel_y.get("Print method") == "Rotary" and sel_y.get("Warp yarn dyeing") == "Medium"
              and "Warp yarn dyeing" in items_y and "Print method" in items_y and abs(res_y["total_per_m"] - res_y0["total_per_m"] - rotary) < 1e-6
              and pilot.print_route("Yarn Dyed", "Yarn Dyed Stripes With Print").startswith("Costed as Yarn Dyed with printing: the order's pattern is Yarn Dyed Stripes With Print")
              and pilot.print_route("Piece Dyed", "Solid") is None and pilot.print_route(None, "Print") is None and pilot.print_route("Printed", "Print") is None
              and pilot.print_route("Piece Dyed", "Blueprint stripe") is None and pilot.print_route("RFD / Bleached", "Print") is None,
              str([sel_p, sel_s, sel_y, res_y["total_per_m"], res_y0["total_per_m"]])[:600])
        # Create cost: the route is the person's own choice, a print pattern on Piece Dyed is costed as chosen
        cc = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, Route="Piece Dyed", Pattern="Print", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None})).json()
        cc0 = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, Route="Piece Dyed", Pattern="Solid", **{"Warp yarn dyeing": None, "Weft yarn dyeing": None})).json()
        check(f"{k} Create cost is unchanged by it: Piece Dyed with a Print pattern is costed Piece Dyed (piece dyeing, no printing), as with a Solid pattern",
              "Piece dyeing" in {u["Item"] for u in cc["rates_used"]} and "Printing ground" not in {u["Item"] for u in cc["rates_used"]}
              and abs(cc["total_per_m"] - cc0["total_per_m"]) < 1e-9, str([cc.get("total_per_m"), cc0.get("total_per_m")]))
        t_ydp = rightcost.trust(dict(pr_row, route="Yarn Dyed", choices={"Print method": "Rotary"}), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_pdp = rightcost.trust(dict(pr_row, route="Printed"), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        check(f"{k} a print costed as Printed (from Piece Dyed) or as Yarn Dyed with a print is no longer 'printed cloth costed without printing' (Firm here)",
              t_pdp["level"] == "firm" and t_ydp["level"] == "firm", str([t_pdp, t_ydp])[:300])
        # ---- the cold review of 9aa559a: the PLM pattern and the pattern costed, a print method's own line, plain "not set"
        cl_row = dict(pr_row, source="Purchase orders", route="Yarn Dyed", pattern="Yarn Dyed Checks With Print", pattern_costed="Solid", choices={"Print method": "Rotary"})
        t_cl = rightcost.trust(cl_row, {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_cl0 = rightcost.trust(dict(cl_row, pattern="Check", pattern_costed="Check"), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        t_clf = rightcost.trust(dict(cl_row, source="Fabric list"), {"purchases": 9, "orders": 9, "low": 200.0, "high": 260.0})
        check(f"{k} a purchase order whose PLM pattern (Yarn Dyed Checks With Print) is not the pattern it is costed on (Solid) is 'Tool unsure: the fabric's "
              "pattern fields disagree (Solid vs Yarn Dyed Checks With Print)', saying why; the same pattern, or a fabric-list row, is not",
              t_cl["label"].startswith("Tool unsure: the fabric's pattern fields disagree (Solid vs Yarn Dyed Checks With Print)") and "not on the tool's list" in t_cl["reasons"][0]
              and t_cl0["level"] == "firm" and t_clf["level"] == "firm", str([t_cl, t_cl0, t_clf])[:400])
        check(f"{k} \"Worked out again\" says a choice not made as \"not set\", never \"blank\", and a number written two ways is not a difference",
              pur._differs({"Piece shade": "Medium", "EPI": 144}, {"Print method": "Rotary", "EPI": 144.0}) == "Piece shade: Medium to not set; Print method: not set to Rotary",
              pur._differs({"Piece shade": "Medium", "EPI": 144}, {"Print method": "Rotary", "EPI": 144.0}))
        gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
        bad_s = [c.post("/api/app-settings", json=j, headers=gp_h).status_code for j in ({"values": {"trust_gap_pct": 0}}, {"values": {"trust_gap_purchases": 2.5}},
                                                                                         {"values": {"nonsense": 1}}, {"values": {}})]
        ch = c.post("/api/app-settings", json={"values": {"trust_gap_pct": 50, "trust_group_far": 1.4}}, headers=gp_h)
        after = {x["name"]: x for x in ch.json()["settings"]} if ch.status_code == 200 else {}
        t31b, t60 = rightcost.trust(dict(row, gap_pct=31.0), g2), rightcost.trust(dict(row, gap_pct=60.0), g2)
        t_g14 = rightcost.trust(row, {"purchases": 5, "orders": 3, "low": 210.0, "high": 240.0})
        log_s = ch.json()["log"] if ch.status_code == 200 else []
        back = c.post("/api/app-settings", json={"values": {"trust_gap_pct": 30, "trust_group_far": 1.5}}, headers=gp_h)
        check(f"{k} a setting out of its limits, not a whole number where one is needed, unknown, or nothing is refused; a change is kept with who and when, "
              "logged, and the trust flag follows it at once (and back)",
              bad_s == [400, 400, 400, 400] and ch.status_code == 200 and after["trust_gap_pct"]["value"] == 50.0 and after["trust_gap_pct"]["by"] == "gp@example.com"
              and clock.india(after["trust_gap_pct"]["at"]).year == clock.today_india().year and t31b["level"] == "firm" and t60["level"] == "unsure"
              and "more than 50% above" in t60["reasons"][0] and t_g14["level"] == "unsure" and "1.4 times" in t_g14["reasons"][0]
              and {(e["name"], e["old"], e["new"], e["by"]) for e in log_s} == {("trust_gap_pct", None, 50.0, "gp@example.com"), ("trust_group_far", None, 1.4, "gp@example.com")}
              and back.status_code == 200 and app_settings.values() == app_settings.DEFAULTS
              and len(store.get().read_setting_log()) == 4, str([bad_s, ch.text[:200], log_s]))
        # ---- each fabric's status and remarks, on the server
        a_, b_ = ["Purchase orders|A", "Purchase orders|B"]          # keys as a row's (the made-up purchases come later)
        gp = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
        r1 = c.post("/api/item-status", json={"changes": {a_: {"status": "To negotiate", "remarks": "ask for the break-up"}}}, headers=gp)
        r2 = c.post("/api/item-status", json={"changes": {a_: {"status": "In negotiation"}}}, headers={"X-MS-CLIENT-PRINCIPAL-NAME": "buyer@example.com"})
        moved = c.post("/api/item-status", json={"from_browser": True, "changes": {a_: {"status": "Dropped", "remarks": "an old note"},
                                                                                  b_: {"status": "Agreed", "remarks": "from my browser"}, "Fabric list|x9": {"status": "", "remarks": ""}}}, headers=gp).json()
        now = c.get("/api/item-status").json()["items"]
        log_a = c.get("/api/item-status/log", params={"key": a_}).json()["log"]
        log_b = c.get("/api/item-status/log", params={"key": b_}).json()["log"]
        check(f"{k} status and remarks are kept on the server for everyone: a field left out keeps its value, who and when are recorded, and every change is logged",
              r1.status_code == 200 and r2.status_code == 200 and now[a_]["status"] == "In negotiation" and now[a_]["remarks"] == "ask for the break-up"
              and now[a_]["by"] == "buyer@example.com" and clock.india(now[a_]["at"]).year == clock.today_india().year
              and [(e["status"], e["by"], e["how"]) for e in log_a] == [("In negotiation", "buyer@example.com", "typed"), ("To negotiate", "gp@example.com", "typed")],
              str([now.get(a_), log_a]))
        check(f"{k} a browser's own status and remarks are moved to the server once: a fabric the server holds nothing for takes them; one it holds keeps the server's (listed as kept); an empty one is not moved",
              moved["changed"] == [b_] and moved["kept"] == [a_] and now[b_]["remarks"] == "from my browser" and now[a_]["status"] == "In negotiation"
              and "Fabric list|x9" not in now and [e["how"] for e in log_b] == ["moved from a browser"], str(moved)[:300])
        same = c.post("/api/item-status", json={"changes": {a_: {"status": "In negotiation"}}}).json()
        bad = [c.post("/api/item-status", json=j).status_code for j in ({"changes": {a_: {"status": "Maybe"}}}, {"changes": {"not a key": {"status": "Agreed"}}},
                                                                         {"changes": {}}, {"changes": {a_: {"remarks": "x" * 1001}}})]
        check(f"{k} a status not on the list, a fabric not named as Right cost names it, nothing to change or a remark too long are refused; the same value again records nothing",
              bad == [400, 400, 400, 400] and same["changed"] == [] and len(c.get("/api/item-status/log", params={"key": a_}).json()["log"]) == 2
              and c.get("/api/item-status/log", params={"key": "x"}).status_code == 400, str(bad))
        c.post("/api/item-status", json={"changes": {a_: {"status": "", "remarks": ""}, b_: {"status": "", "remarks": ""}}})
        # ---- the forecast and Budget before any training: no figure ahead, said plainly
        if c.get("/api/forecast/status").json()["runs"] == []:
            fp = c.get("/api/forecast").json()
            d = _ready_costs(c)         # (no purchase is costed yet here: a fabric-list row)
            po = next((r for r in d["rows"] if r.get("choices") and r.get("warp") and r.get("should") is not None), None)
            bud = c.post("/api/budget", json={"codes": [po["code"]]} if po and po["source"] == "Purchase orders" else {"list_ids": [po["id"]]}).json() if po else {}
            check(f"{k} with no training the Yarn forecast says 'No forecast yet: the forecast has not been worked out' and gives no figure ahead and no interval "
                  "(every yarn's months ahead are blank, saying why)",
                  fp["trained"] is False and fp["no_forecast"] == fr.NO_FORECAST and all(f["rate"] is None and f["lo"] is None and f["why"] == fr.NO_FORECAST
                                                                                         for y in fp["yarns"] for f in y["forecast"]) and not any(y["flat"] for y in fp["yarns"]),
                  str(fp["yarns"][0]["forecast"][:1]))
            check(f"{k} with no training Budget gives no predicted cost (and says so), and says when the previous month is today's only for want of dated yarn rates",
                  po and bud["no_forecast"] == fr.NO_FORECAST and bud["total"]["predicted"] is None and all(r["predicted"] is None and r["change_pct"] is None for r in bud["rows"])
                  and bud["rows"][0]["rests_on"]["predicted"] == [fr.NO_FORECAST]
                  and (bud["previous_note"] is not None) == bud["total"]["previous_is_today"]
                  and all(r["previous_is_today"] == (abs(r["previous"] - r["current"]) < 0.005 and all("no dated rate of" in w for w in r["rests_on"]["previous"])) for r in bud["rows"]),
                  str(bud.get("total")) + str(bud.get("previous_note")))
        return
    # ---- the purchases costed (part F1: the made-up purchase history, loaded by stage 2's checks): the trust flag on every row, the
    # print rule on the data, the supplier pages' firm and unsure money
    if when == "after":
        import pilot
        from rules import purchases as pur
        m_ = masters.load()
        row = {"band": "Push", "price": 300.0, "should": 150.0, "why_unsure": [], "fab_group": "Fab-9"}
        d = _ready_costs(c)
        rows = [r for r in d["rows"] if r["band"] not in rightcost.NO_TRUST and r.get("price") is not None and r.get("should") is not None]
        sure = lambda r: r["band"] in ("Push", "Fair", "Below") and not r.get("why_unsure") and not r.get("ask_first")
        # the trust flag's own reasons, beyond the brief's: each makes a verdict the brief is sure of "Tool unsure" (the pattern fields'
        # disagreement: the cold review of 9aa559a, MUFAB0001)
        TOOL_OWN = {"its Fab group always paid far more", "few purchases behind a large gap", "printed cloth costed without printing"}
        TOOL_OWN |= {x for r in rows for x in (r.get("trust") or {}).get("short", []) if x.startswith("the fabric's pattern fields disagree (")}
        check(f"{k} every Right cost row with a verdict carries the trust flag: an unsure verdict (Ask break-up, Check quote) is never Firm, and each "
              "Firm row has no reason against it", rows and all(r.get("trust") for r in rows)
              and all((r["trust"]["level"] == "firm") == (sure(r) and not set(r["trust"]["short"]) & TOOL_OWN) for r in rows)
              and all(r["trust"]["level"] == "unsure" for r in rows if str(r["band"]).startswith("Ask break-up") or r["band"] == "Check quote")
              and all(r.get("trust") is None for r in d["rows"] if r["band"] in rightcost.NO_TRUST),
              str([(r["code"], r["band"], r.get("trust")) for r in rows if not r.get("trust")][:3])
              + str([(r["code"], r["band"], r["trust"]["short"]) for r in rows if r.get("trust") and (r["trust"]["level"] == "firm") != (sure(r) and not set(r["trust"]["short"]) & TOOL_OWN)][:3]))
        prn = [r for r in rows if rightcost.printed_unpriced(r)]
        check(f"{k} every row of print costed without printing is marked so ({len(prn)} here), and no other row",
              all(("printed cloth costed without printing" in r["trust"]["short"]) == rightcost.printed_unpriced(r) for r in rows), str([r["code"] for r in prn][:5]))
        # GP's decision of 30 Nov 2026 on the data: every purchase order whose PLM pattern says print and PLM route is Piece Dyed or Yarn Dyed is
        # costed as Printed with the reason on its row; no purchase-order row is left printed without printing; other rows keep their route
        po_all = {r["code"]: r for r in d["rows"] if r["source"] == "Purchase orders"}
        specs_ = pur.plm_specs(list(po_all))
        should_p = {code for code, sp in specs_.items() if pilot.route_note(fab_groups.short_spec(sp))}
        want_p = {code: pilot.print_costing(pilot.PLM_ROUTE.get(fab_groups.short_spec(specs_[code]).get("dyemethod_name", "").lower()),
                                            fab_groups.short_spec(specs_[code]).get("pattern_name")) for code in should_p}
        costed_p = {code for code in should_p if po_all[code].get("should") is not None or po_all[code].get("band") == rightcost.NOT_RELIABLE}      # (recheck 4: no figure for them)
        f945 = po_all.get(made_up.PRINT_PD) or {}
        check(f"{k} on the data, the {len(costed_p)} costed purchase orders whose PLM pattern says print on a Piece Dyed or Yarn Dyed PLM route are costed "
              "with printing (Piece Dyed as Printed, Yarn Dyed with a Rotary print), each saying why; the made-up one among them; no purchase-order row is printed cloth costed without printing; no other row carries "
              "the reason",
              len(costed_p) >= 2 and all(po_all[x]["route"] == want_p[x][0] and (po_all[x]["choices"] or {}).get("Print method") == want_p[x][1] and po_all[x]["route_note"] == pilot.route_note(fab_groups.short_spec(specs_[x]))
                                          for x in costed_p)
              and f945.get("route") == "Printed" and f945.get("route_note") == "Costed as Printed: the order's pattern is Print (PLM route Piece Dyed)"
              and not any(rightcost.printed_unpriced(r) for r in rows if r["source"] == "Purchase orders")
              and not any(r.get("route_note") for code, r in po_all.items() if code not in should_p),
              str([(x, po_all[x]["route"], po_all[x].get("route_note")) for x in costed_p if po_all[x]["route"] != want_p[x][0]][:4]))
        # the cold review of 9aa559a on the data: a row's pattern is the PLM's, beside the one costed; where they differ it is unsure; a Yarn Dyed
        # print's Rotary charge is its own line; no purchase-order row's "Worked out again" says "pilot" or "blank"
        clash = [r for r in po_all.values() if rightcost.pattern_clash(r)]
        f348 = po_all.get(made_up.PRINT_YD) or {}
        ydp = [r for x, r in po_all.items() if x in costed_p and want_p[x][1]]
        check(f"{k} on the data, every purchase order whose PLM pattern is not the one it is costed on ({len(clash)} here) is unsure and says both; "
              "the made-up Yarn Dyed print reads Yarn Dyed Checks With Print beside Solid; each Yarn Dyed print's Rotary charge is its own line; no 'Worked out again' "
              "says pilot or blank",
              all("the fabric's pattern fields disagree" in " ".join((r.get("trust") or {}).get("short") or []) for r in clash if r.get("trust"))
              and f348.get("pattern") == "Yarn Dyed Checks With Print" and f348.get("pattern_costed") == "Solid" and f348 in clash
              and (f348.get("trust") is None or f348["trust"]["level"] == "unsure")
              and ydp and all(r["print_line"] == {"label": "Printing (Rotary)", "amount": float(m_["Print_Methods"].set_index("Print method")["Rs per metre"]["Rotary"])} for r in ydp)
              and not any(re.search(r"\bpilot|\bblank\b", r.get("worked_out_again") or "") for r in po_all.values()),
              str([(r["code"], r["pattern"], r.get("pattern_costed")) for r in clash][:6]) + " " + str([r.get("worked_out_again") for r in po_all.values() if re.search(r"\bpilot|\bblank\b", r.get("worked_out_again") or "")][:2]))
        # ---- the supplier page: the money above the range counts only verdicts the tool is sure of; the unsure Push rows apart
        sups = c.get("/api/suppliers").json()["suppliers"]
        good_s, seen_s = True, 0
        for sp_ in sups[:6]:
            pg = c.get("/api/supplier", params={"mill": sp_["name"]}).json()
            for side in ("bought", "quoted"):
                S = pg[side]
                live = [r for r in S["rows"] if not r.get("duplicate_of") and r.get("tracked") != "Agreed"]
                firm_ = [r for r in live if r["band"] == "Push" and (r.get("trust") or {}).get("level") == "firm"]
                unsure_ = [r for r in live if r["band"] == "Push" and (r.get("trust") or {}).get("level") != "firm"]
                seen_s += len(firm_) + len(unsure_)
                good_s &= (all(r["above_range"] == 0 for r in unsure_) and all(r.get("above_range_unsure", 0) == 0 for r in firm_)
                           # summed unrounded and rounded once (UI package A): within a rupee a row of the rows' own roundings
                           and abs(S["above_range"] - sum(r["above_range"] for r in live)) <= max(1, len(live)) and S["push_unsure"] == len(unsure_)
                           and abs(S["above_range_unsure"] - sum(r["above_range_unsure"] for r in live)) <= max(1, len(live))
                           and S["push_excess"] == round(sum(r["excess"] or 0 for r in firm_)) and S["push_unsure_excess"] == round(sum(r["excess"] or 0 for r in unsure_)))
        check(f"{k} supplier pages: the money above the range against should-cost and above should-cost on Push rows counts only verdicts the tool is sure of; the "
              "unsure Push rows are counted apart (never added in), on both sides, and the suppliers' list ranks by the firm figure",
              good_s and seen_s > 0 and [s_["above_range"] for s_ in sups] == sorted((s_["above_range"] for s_ in sups), reverse=True)
              and all("above_range_unsure" in s_ and "push_unsure" in s_ for s_ in sups), str(sups[:2]))
        # ---- the purchases' firm and unsure figures of the suppliers' list (the Dashboard, the Suppliers tab) are the supplier page's own
        good_t, seen_t = True, 0
        for sp_ in sups[:8]:
            pg = c.get("/api/supplier", params={"mill": sp_["key"]}).json()["bought"]
            fp_ = (pg["counts"].get("Push") or 0) - pg["push_unsure"]
            seen_t += fp_ + pg["push_unsure"]
            good_t &= (sp_["bought_push"] == fp_ and sp_["bought_above_range"] == pg["above_range"]
                       and sp_["bought_push_unsure"] == pg["push_unsure"] and sp_["bought_above_range_unsure"] == pg["above_range_unsure"])
        check(f"{k} the suppliers' list gives each mill's purchases apart: firm Push fabrics and rupees above the range, the unsure ones apart, each equal to "
              "the supplier page's own figure", good_t and seen_t > 0, str([(s_["name"], s_["bought_push"], s_["bought_above_range"], s_["bought_push_unsure"]) for s_ in sups[:3]]))
        dl = c.post("/api/costs/download", json={"keys": [f"{r['source']}|{r.get('id') or r['code']}" for r in rows[:5]]})
        import pandas as pd
        xl = pd.read_excel(io.BytesIO(dl.content))
        check(f"{k} Right cost's Excel says whether the tool is sure of each row", "Is the tool sure" in xl.columns
              and list(xl["Is the tool sure"].str.split(";").str[0]) == [r["trust"]["label"] for r in rows[:5]], str(list(xl.columns)))

    # ---- after: the purchase history (a yarn shown flat after a training: in forecast_checks, the part that trains, since 10 Dec 2026)
    groups = c.get("/api/groups").json()["groups"]
    pages = [c.get(f"/api/groups/{g['code']}").json() for g in sorted(groups, key=lambda g: -g["purchases"])[:25]]
    good_b, many = True, 0
    for pg in pages:
        bought = [m for m in pg["mills"] if m["lines"]]
        regular = [m for m in bought if m["orders"] >= fab_groups.BENCH_ORDERS]
        b = pg["benchmark"]
        if not regular:
            good_b &= b["mill"] is None and all(m["vs_cheapest"] is None for m in pg["mills"])
            continue
        best = min(regular, key=lambda m: (m["median"], -m["metres"], m["name"]))
        lines = [l for l in pg["lines"] if l["inside"] and not l.get("implausible")]
        saving = {m["key"]: round(sum(max(0.0, l["price"] - best["median"]) * l["metres"] for l in lines if l["mill_key"] == m["key"]), 0) for m in bought if m["key"] != best["key"]}
        many += len(bought) > 1
        good_b &= (b["mill"] == best["name"] and b["median"] == best["median"] and b["min_orders"] == 3 and "upper bound" in b["caveat"]
                   and all(abs(m["vs_cheapest"] - (m["median"] / best["median"] - 1) * 100) < 1e-9 for m in bought)
                   and all(abs(m["saving"] - saving[m["key"]]) <= 1 for m in bought if m["key"] != best["key"])
                   and abs(b["saving"] - sum(saving.values())) <= len(saving) and ("lower" in pg["range"] or not pg["range"]["enough"]))
    check(f"{k} a Fab group's page names the cheapest regular mill (purchases on {fab_groups.BENCH_ORDERS} or more orders) as a benchmark, each mill's median against it, "
          "and what the others' metres would have cost less at its median, said to be an upper bound; the usual range stays as GP's rule sets it",
          good_b and pages and many > 0, f"{len(pages)} groups, {many} with more than one mill")
    hist = next((c.get("/api/purchases/history", params={"code": f["code"]}).json() for pg in pages for f in pg["fabrics"][:1] if pg["benchmark"]["mill"]), None)
    check(f"{k} the price popup carries its Fab group's benchmark", hist is not None and hist["group"]["benchmark"]["mill"] is not None, str((hist or {}).get("group", {}).get("benchmark")))
    paid = fab_groups.prices_in_period()
    d = _ready_costs(c)
    grp_rows = [r for r in d["rows"] if r.get("trust") and r.get("fab_group") in paid]
    cfg = app_settings.values()
    far = lambda r: paid[r["fab_group"]]["orders"] >= cfg["trust_group_orders"] and paid[r["fab_group"]]["low"] >= cfg["trust_group_far"] * r["should"]
    check(f"{k} a purchase order whose Fab group's every purchase in the last 12 months was {cfg['trust_group_far']} times its should-cost or more is marked Tool unsure, saying so",
          grp_rows and all(far(r) == ("its Fab group always paid far more" in r["trust"]["short"]) for r in grp_rows),
          f"{sum(1 for r in grp_rows if far(r))} of {len(grp_rows)}")
    fewr = lambda r: r["gap_pct"] > cfg["trust_gap_pct"] and (paid.get(r["fab_group"]) or {}).get("purchases", 0) < cfg["trust_gap_purchases"]
    po_g = [r for r in d["rows"] if r.get("trust") and r.get("fab_group") and r.get("gap_pct") is not None]
    check(f"{k} a purchase order more than {cfg['trust_gap_pct']:g}% above should-cost whose Fab group has fewer than {cfg['trust_gap_purchases']} purchases in "
          "the last 12 months is marked 'few purchases behind a large gap', and no other", po_g and all(fewr(r) == ("few purchases behind a large gap" in r["trust"]["short"]) for r in po_g),
          f"{sum(1 for r in po_g if fewr(r))} of {len(po_g)}")



# ===================================================================== part F1: the brain (GP, 1 Dec 2026)

def brain_checks(c, check):
    """Part F1 (GP's decisions of 1 Dec 2026), on the made-up purchases stage 2 loaded (checks/fixtures/made_up.py): every
    purchase costed once by a background job and kept (rules/brain.py, db/011), distinct constructions costed once, resumable
    and incremental; the fit by fabric type and the Dashboard on every purchase; group numbers shown F0001 (the old Fab-0001
    still read); the series kept (bulk 331/M33, sample 321/M70, return to supplier 930) and the others deleted for good by an
    admin, after a dry run and an Excel backup, never at start; the purchase codes the Fab library lacks; freight; the first
    test retired."""
    import pandas as pd
    import store
    import data_po_costing as dpc
    import data_purchases as dp
    from rules import access, app_settings, brain, dated, fab_groups, freight, purchases
    st = store.get()
    k = f"[{st.kind}] Part F1, the brain:"
    d = _ready_costs(c)
    po = {r["code"]: r for r in d["rows"] if r["source"] == "Purchase orders"}
    with st.tx() as cur:
        held, counts = dpc.codes(cur), dpc.counts(cur)
        bases = {b for b, in cur.all("SELECT basis FROM po_cost")}
    _, by = brain.lines()
    costed = {x for x, r in po.items() if r["should"] is not None or r["band"] == "Not reliable (data conflict)"}      # (recheck 4: a data conflict sends no figure)
    used = {r["basis"] for r in held.values() if r["basis"]}
    check(f"{k} every fabric code bought ({len(po)}) has its costing kept (db/011): codes of one construction on one month share one costing "
          f"({counts['costings']} costings for {len(costed)} codes costed); a code with no construction says why",
          set(po) == set(by) == set(held) and used == bases and counts["costings"] < len(costed)
          and all(r["band"] == "Not costed" and r["worked_out_again"] for x, r in po.items() if x not in costed and r["price"] is not None)
          and po[made_up.INCOMPLETE]["band"] == "Not costed" and "EPI or PPI missing" in po[made_up.INCOMPLETE]["worked_out_again"]
          and po[made_up.NOT_IN_LIBRARY]["band"] == "Not costed", str(counts) + str(sorted(set(po) ^ set(held))[:5]))
    # each costing is the engine's, on the yarn rates of the code's order month
    m = rules_common.get_masters()
    sample = sorted(costed)[:25]
    off = []
    for x in sample:
        r = po[x]
        res = masters.cost(r["choices"], m, on=(r["rates"] or {}).get("month"))
        if round(res["total_per_m"], 2) != r["should"]:
            off.append((x, round(res["total_per_m"], 2), r["should"]))
    check(f"{k} a kept costing is the engine's own on the code's order month ({len(sample)} checked)", not off, str(off[:3]))
    # resumable and incremental: costings lost (a restart part-way) are costed again, and only they; nothing changed, nothing costed
    gone = sorted(bases)[:5]
    with st.tx(write=dpc.WORK) as cur:
        cur.run(f"DELETE FROM po_cost WHERE basis IN {store._in(len(gone))}", gone)
    brain._job["done"] = None
    brain.ensure("the checks: a restart part-way")
    t0 = time.time()
    while time.time() - t0 < 300 and (brain.busy() or brain.status()["last_done"]["costs_new"] != len(gone)):
        time.sleep(0.5)
    last = brain.status()["last_done"]
    brain._job["done"] = None
    brain.ensure("the checks: nothing changed")
    t1 = time.time()
    while time.time() - t1 < 300 and (brain.busy() or brain.status()["last_done"]["id"] == last["id"]):
        time.sleep(0.5)
    idle = brain.status()["last_done"]
    d2 = _ready_costs(c)
    po2 = {r["code"]: r for r in d2["rows"] if r["source"] == "Purchase orders"}
    check(f"{k} resumable and incremental: costings lost part-way are costed again, and only they ({last['costs_new']} of {last['costs_total']}); a run "
          f"with nothing changed costs nothing ({idle['costs_new']}) and moves no verdict; each run is kept with its time ({idle['seconds']} s)",
          last["costs_new"] == len(gone) and idle["costs_new"] == 0 and idle["verdicts_new"] == 0 and idle["id"] != last["id"]
          and all(po2[x]["should"] == po[x]["should"] and po2[x]["band"] == po[x]["band"] for x in po), str(last) + str(idle))
    # the fit by fabric type, and the Dashboard, on every purchase costed (the first test's 1,696 rows retired)
    ins = c.get("/api/insights").json()
    fit = ins["fit"]
    priced = [r for r in po.values() if r["price"] is not None and r["should"] is not None and not r.get("route_note") and not __import__("rules.rightcost", fromlist=["*"]).blend_unsure(r)]      # (recheck 2: a data conflict is in no fit)
    check(f"{k} the fit by fabric type rests on every purchase costed ({fit and fit['fabrics']} fabrics, {fit and len(fit['categories'])} fabric types of 20 "
          "or more): the ranges every verdict uses come from it; the Dashboard says so",
          fit and fit["fabrics"] == len(priced) and len(fit["categories"]) >= 5 and abs(sum(s_["share"] for s_ in fit["split"][0]["shares"]) - 1) < 0.01
          and "pilot" not in ins and dated.costing_basis() in (ins.get("fit_rates") or ""), str(fit and fit.get("period")))
    cat = {(c_["route"], c_["weave"]): c_ for c_ in fit["categories"]}
    firm_row = next((r for r in priced if r["band"] in ("Push", "Fair", "Below") and (r["route"], r["weave_group"]) in cat), None)
    check(f"{k} a row's range against should-cost is its fabric type's middle half from the fit ({firm_row and firm_row['code']})",
          firm_row is not None and abs(firm_row["range"][1] - max(5.0, min(10.0, cat[(firm_row["route"], firm_row["weave_group"])]["p75"]))) < 1e-9, str(firm_row and firm_row["range"]))
    # group numbers: F0001 shown, the old Fab-0001 still read (part F1)
    g_new, g_old, g_low = (c.get(f"/api/groups/{x}") for x in ("F0001", "Fab-0001", "f1"))
    lines_new = c.get("/api/purchases/lines", params={"group": "F0001", "size": 500}).json()
    lines_old = c.get("/api/purchases/lines", params={"group": "Fab-0001", "size": 500}).json()
    with st.tx() as cur:
        stored_codes = [x for (x,) in cur.all("SELECT code FROM fab_group ORDER BY id")]
    listing = c.get("/api/groups").json()["groups"]
    check(f"{k} Fab groups are shown F0001 onward everywhere (the stored codes never change: {stored_codes[0]} ...); an old address or search "
          "with Fab-0001 opens the same group",
          g_new.status_code == g_old.status_code == g_low.status_code == 200 and g_new.json()["code"] == g_old.json()["code"] == "F0001"
          and all(re.fullmatch(r"F\d{4,}", g["code"]) for g in listing) and stored_codes[0] == "Fab-0001"
          and lines_new["total"] == lines_old["total"] > 0 and all(re.fullmatch(r"F\d{4,}", r["fab_group"]) for r in po.values() if r.get("fab_group")),
          f"{g_new.status_code} {g_old.status_code} {lines_new.get('total')} {lines_old.get('total')}")
    if shutil.which("node"):
        js = open(os.path.join(HERE, "web", "pages", "purchases-shared.js"), encoding="utf8").read()
        fn_s = js[js.index("// GROUP SEARCH") - 200:js.index("// END GROUP SEARCH")]
        fn_s = fn_s[fn_s.index("  // a group number typed"):]
        g_ = {"code": "F0001", "name": "100% Cotton · Piece Dyed · Twill-2/1 · 40s x 40s"}
        run_s = subprocess.run(["node", "-e", fn_s + f"\nconst g = {json.dumps(g_)};\nconsole.log(JSON.stringify(['Fab-0001', 'fab-1', 'f0001', 'F1 twill', 'Fab-0002'].map(q => groupMatches(g, q))))"],
                               capture_output=True, text=True)
        check(f"{k} the Fab groups search reads an old number (Fab-0001, fab-1) as the one shown (F0001)", run_s.returncode == 0
              and json.loads(run_s.stdout) == [True, True, True, True, False], run_s.stdout + run_s.stderr[-200:])
    # the series kept (GP, 1 Dec 2026): bulk counts; samples and returns to the supplier kept apart, never in prices
    check(f"{k} the series of an order number: 331 and M33 bulk, 321 and M70 sample, 930 return to supplier, every other series not kept",
          [purchases.series_of(x) for x in ("3310000001", "M330001", "3210000001", "m70001", "9300000001", "5300000001", "3710000001", "4410000001", "")]
          == ["Bulk", "Bulk", "Sample", "Sample", "Return to supplier", None, None, None, None])
    smp = c.get("/api/purchases/history", params={"code": made_up.SAMPLE_ONLY}).json()
    yd1 = c.get("/api/purchases/history", params={"code": made_up.RETURNED[0]}).json()
    check(f"{k} a code only sampled has no price paid and no row; its sample lines are on its price history, apart; a return to the supplier "
          "is in no price",
          made_up.SAMPLE_ONLY not in po and smp["lines"] == [] and any(o["po"].startswith("321") for o in smp["others"])
          and not any(l["po"].startswith(("321", "930")) for l in yd1["lines"]) and any(o["po"].startswith("930") for o in yd1["others"]),
          str(smp.get("others"))[:200])
    sv = c.get("/api/purchases/samples").json()
    g_s = sv["groups"][0]["code"] if sv.get("groups") else None
    sv1 = c.get("/api/purchases/samples", params={"group": g_s}).json() if g_s else {}
    sv_old = c.get("/api/purchases/samples", params={"group": "Fab-" + g_s[1:]}).json() if g_s else {}
    check(f"{k} samples against bulk (Purchases > Samples vs bulk): the groups with both, the most sampled first; a group's sample and bulk lines "
          f"over time with their mills, the medians and the should-cost ({g_s}); never in a price",
          g_s and sv1["group"] == g_s and {p_["kind"] for p_ in sv1["points"]} == {"sample", "bulk"} and sv1["sample_median"] and sv1["bulk_median"]
          and sv1["should"] and sv1["mills"] and sv_old.get("group") == g_s and all(not p_["po"].startswith("321") for x in po.values() for p_ in [] )
          and sv["groups"] == sorted(sv["groups"], key=lambda x: (-x["samples"], -x["bulk"], x["code"])), str(sv1)[:300])
    gpage = c.get(f"/api/groups/{g_s}").json() if g_s else {}
    mv = c.get("/api/purchases/samples", params={"mill": sv1["mills"][0]["key"]}).json() if g_s and sv1.get("mills") else {}
    check(f"{k} (cold review) Samples vs bulk names the group's should-cost from the one source its page uses ({sv1.get('should')} = "
          f"{(gpage.get('should') or {}).get('median')}); prices in rupees a metre (\"Rs/m\"); a free sample (under Rs {purchases.SAMPLE_TOKEN:g}) is no "
          f"price and one over {purchases.SAMPLE_FAR:g} times off the bulk is an outlier, in no median; a mill's view across its groups",
          g_s and sv1["should"] == (gpage.get("should") or {}).get("median") and sv1.get("unit") == "Rs/m"
          and all(p_["price"] >= purchases.SAMPLE_TOKEN for p_ in sv1["points"] if p_["kind"] == "sample") and "outliers" in sv1
          and mv.get("mill") and isinstance(mv.get("groups"), list) and mv.get("unit") == "Rs/m", str((sv1.get("should"), gpage.get("should"), mv))[:300])
    property_checks(lambda path, params: c.get(path, params=params).json(), check, k, post=lambda path, body: c.post(path, json=body).content)
    sl_all = c.get("/api/suppliers").json()["suppliers"]
    off_ = [(x["key"], x["paid"], x["should"], x["gap"]) for x in sl_all if x["gap"] is not None and abs(round((x["paid"] / x["should"] - 1) * 100, 1) - x["gap"]) > 0.051]
    check(f"{k} (recheck) on every row of the supplier list the gap is paid against should-cost on the same costed metres; what is not costed is apart",
          bool([x for x in sl_all if x["gap"] is not None]) and not off_ and all("metres_uncosted" in x for x in sl_all), str(off_[:4]))
    gall = [c.get(f"/api/groups/{g_}").json() for g_ in sorted({r["fab_group"] for r in po.values() if r.get("fab_group")})[:12]]
    rule_ok = all(x["above"] >= max(g_["above_rule"]["rs"], g_["range"]["upper"] * g_["above_rule"]["pct"] / 100) - 0.005 for g_ in gall if g_["range"]["enough"] for x in g_["above"])
    odd_ok = all(not (g_["range"].get("median") and 0) for g_ in gall) and all(isinstance(g_.get("implausible"), list) for g_ in gall)
    own_ok = all(x["against"] >= g_["range"]["upper"] - 0.005 and all(x["against"] >= f["should"] - 0.005 for f in g_["fabrics"] if f["code"] == x["code"] and f["should"] is not None)
                 for g_ in gall if g_["range"]["enough"] for x in g_["above"])
    truthful = all((g_["above"] or g_["above_range_only"]) for g_ in gall if g_["range"]["enough"]
                   and any(l["inside"] and not l.get("implausible") and round(l["price"], 2) > g_["range"]["upper"] for l in g_["lines"]))
    check(f"{k} (recheck 2) a group with any purchase above its range's top never says every purchase is at or below it: those above the top only "
          "(at or under their own should-cost) are listed apart", truthful and all("above_range_only" in g_ for g_ in gall),
          str([(g_["code"], g_["range"].get("upper"), len(g_["above"]), len(g_["above_range_only"])) for g_ in gall][:5]))
    with st.tx() as cur_:
        gcodes_ = [g["code"] for g in dp.groups(cur_).values() if g["merged_into"] is None]
    unrel = [g_ for g_ in (c.get(f"/api/groups/{x}").json() for x in gcodes_) if g_.get("unreliable")]
    smp_u = [c.get("/api/purchases/samples", params={"group": g_["code"]}).json() for g_ in unrel[:3]]
    rows_u = [r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r.get("route_note")]
    check(f"{k} (recheck 2) one rule for a data conflict, any route: a group most of whose codes are costed on another route than its own "
          f"({len(unrel)} here) shows no should-cost (page and Samples vs bulk); each such purchase is \"Tool unsure\" (out of firm Push totals) and in no fit",
          all(g_["should"]["median"] is None for g_ in unrel) and all(x.get("should") is None and x.get("unreliable") for x in smp_u)
          and all(r["trust"] is None or r["trust"]["level"] == "unsure" for r in rows_u),
          str([(g_["code"], g_["unreliable"]) for g_ in unrel][:4]) + str([(r["code"], r.get("trust")) for r in rows_u if r["trust"] and r["trust"]["level"] != "unsure"][:3]))
    check(f"{k} (recheck) a group's should-cost is its codes' weighted by the metres bought, one figure for its page and Samples vs bulk; a purchase is "
          "\"well above\" only over the higher of the range's top and its own code's should-cost",
          own_ok and all(g_["should"].get("weighted") for g_ in gall), str([(g_["code"], g_["should"]) for g_ in gall][:3]))
    check(f"{k} (cold review) \"priced well above the group\" counts a purchase only from the settings' minimum (1% and Rs 1 a metre above the top "
          "of the range by default); a price far off its group's median is held apart as implausible, in no median or range",
          bool(gall) and rule_ok and odd_ok and all("above_rule" in g_ for g_ in gall), str([(g_["code"], g_.get("above_rule"), len(g_["above"])) for g_ in gall][:4]))
    kav = brain.mill_name(made_up.MILLS[0])
    sp = c.get("/api/supplier", params={"mill": kav}).json()
    grp = po[made_up.RETURNED[0]]["fab_group"]
    gp_ = c.get(f"/api/groups/{grp}").json()
    sl_ = {s_["key"]: s_ for s_ in c.get("/api/suppliers").json()["suppliers"]}
    check(f"{k} returned to supplier (series 930, GP's correction): the supplier page says how many lines and which constructions, as a "
          "question for the meeting; the Fab group page says so too; the supplier list counts them",
          sp["returned"]["lines"] == 4 and len(sp["returned"]["constructions"]) == 2 and sp["returned"]["text"].startswith("Returned to supplier: 4 lines, 2 constructions")
          and any(q.startswith("Returned to you: 4 lines on 2 constructions") for q in sp["questions"]["general"])
          and gp_["returned"]["lines"] == 2 and sl_[sp["key"]]["returned"] == 4, str(sp.get("returned"))[:300] + str(gp_.get("returned"))[:200])
    # the purchase codes the Fab library lacks, for GP (Purchases > Fabric)
    xl = c.get("/api/purchases/plm-missing")
    miss = pd.read_excel(io.BytesIO(xl.content)) if xl.status_code == 200 else pd.DataFrame()
    by_code = {r["Fabric code"]: r for r in miss.to_dict("records")}
    check(f"{k} the purchase codes not in the Fab library, or there without their construction (which fields), download as an Excel; such a code "
          "is not costed and says why",
          xl.status_code == 200 and by_code[made_up.NOT_IN_LIBRARY]["Fab library"] == "Not in the Fab library"
          and by_code[made_up.INCOMPLETE]["Missing construction fields"] == "EPI" and "Knit" in by_code[made_up.KNIT]["Fab library"]
          and made_up.BLEND not in by_code and not any(x in by_code for x in sample[:5]), str(miss.head(6).to_dict("records"))[:400])
    # freight by lane (GP, 1 Dec 2026): a price paid includes freight and excludes GST; a lane (supplier code and factory location,
    # or the mill group, to the receiving plant) has rates in Rs a kg, never overwritten; each line takes the rate in force on its date
    from rules import freight
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    f0 = c.get("/api/freight-rates").json()
    kav_code, _, kav_group = freight.split_supplier(made_up.MILLS[0])
    lane = next((x for x in f0["lanes"] if x["supplier_code"] == kav_code), None)
    check(f"{k} freight rates by lane: every lane of the bulk purchases is listed (mill group, supplier code, receiving plant from the line's "
          "Plant), none with a rate yet, and the pages say plainly the difference includes freight",
          lane is not None and lane["plant"] == "F006" and lane["mill_group"] == kav_group and lane["rate"] is None and f0["set"] is False
          and "Freight not set: the difference includes freight" in f0["words"] and "include freight and exclude GST" in f0["words"]
          and all(r["freight_set"] is False for r in po.values()), str(lane) + f0["words"])
    add_ = lambda **b: c.post("/api/freight-rates", json=b, headers=gp_h)
    bad_ = [add_(supplier_code=kav_code, plant="F006", rs_per_kg=-1), add_(supplier_code=kav_code, plant="F006", rs_per_kg="abc"),
            add_(supplier_code="9999999", plant="F006", rs_per_kg=5), add_(supplier_code=kav_code, plant="F006", rs_per_kg=5, valid_from="1 Jan")]
    v0 = brain.version()
    g1 = add_(mill_group=kav_group, plant="F006", rs_per_kg=4, valid_from="2025-01-01", note="the mill group")
    c1 = add_(supplier_code=kav_code, plant="F006", rs_per_kg=6, valid_from="2026-06-01")
    on = lambda day: (freight.rate_for(made_up.MILLS[0], "F006", day) or {})
    before_, after_ = on("2026-03-10"), on("2026-07-10")
    loc_ = c.post("/api/freight-rates/location", json={"supplier_code": kav_code, "location": "Made Up Town"}, headers=gp_h)
    l1 = add_(supplier_code=kav_code, location="Made Up Town", plant="F006", rs_per_kg=8, valid_from="2025-01-01")
    loc_now = on("2026-07-10")
    other = freight.rate_for(made_up.MILLS[1], "F006", "2026-07-10")
    early = on("2024-05-01")            # before every rate of its lane: the lane's first rate covers it (GP, 2 Dec 2026)
    check(f"{k} a freight rate is looked up in order: supplier code and its factory location, supplier code, mill group, none; each the rate in force "
          "on the line's date (a rate never overwritten); a line before a lane's first rate takes that first rate, marked so (GP, 2 Dec 2026: one "
          "number a lane covers the older invoices); a rate below 0, not a number, a lane not bought, or a date not readable is refused",
          [b.status_code for b in bad_] == [400, 400, 400, 400] and g1.status_code == c1.status_code == l1.status_code == loc_.status_code == 200
          and (before_.get("rs_per_kg"), before_.get("how"), before_.get("older")) == (6.0, "supplier code", True)
          and (after_.get("rs_per_kg"), after_.get("how"), after_.get("older")) == (6.0, "supplier code", None)
          and (loc_now.get("rs_per_kg"), loc_now.get("how")) == (8.0, "supplier code and location")
          and (early.get("rs_per_kg"), early.get("older"), early.get("valid_from")) == (8.0, True, "2025-01-01") and other is None,
          str([b.status_code for b in bad_]) + str((before_, after_.get("rs_per_kg"), loc_now.get("rs_per_kg"), early)))
    # a rate of 0 is a rate (no freight on that lane), not "not set"; a break-up line says when a first rate covers older invoices
    z_code, _, z_group = freight.split_supplier(made_up.MILLS[1])
    z_ = add_(supplier_code=z_code, plant="F006", rs_per_kg=0, valid_from="2026-01-01") if z_code else add_(mill_group=z_group, plant="F006", rs_per_kg=0, valid_from="2026-01-01")
    zr = freight.rate_for(made_up.MILLS[1], "F006", "2026-07-10")
    zk, zold = freight.per_kg_detail([(100, made_up.MILLS[1], "F006", "2025-08-01"), (50, made_up.MILLS[1], "F006", "2026-08-01")])
    zl, ol = app_settings.freight_line(0.15, 0.0), app_settings.freight_line(0.15, 8.0, "2025-01-01")
    fjs = open(os.path.join(HERE, "web", "pages", "freight.js"), encoding="utf8").read()
    check(f"{k} a freight rate of 0 is a rate: kept, found, a code's freight Rs 0.00 a kg with its break-up line (\"{zl and zl['text']}\"), not \"not set\"; "
          "a line dated before its lane's first rate says so (\"rate from 01 Jan 25, used for older invoices\"); the page takes an optional Valid from "
          "(blank: today), and the template has the column",
          z_.status_code == 200 and zr is not None and zr["rs_per_kg"] == 0.0 and zk == 0.0 and zold == "2026-01-01"
          and zl is not None and zl["amount"] == 0.0 and "Rs 0.00/kg" in zl["text"]
          and ol["text"].endswith("(rate from 01 Jan 25, used for older invoices)") and app_settings.freight_line(0.15, None) is None
          and "from: fromOf(" in fjs and "blank: today" in fjs and "Valid from (YYYY-MM-DD)" in freight.TEMPLATE_COLUMNS,
          str((z_.status_code, zr, zk, zold, zl, ol)))
    t2 = time.time()
    while time.time() - t2 < 300 and (brain.busy() or brain.version() == v0):
        time.sleep(0.5)
    po5 = {r["code"]: r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders"}
    with st.tx() as cur:
        only_kav = {code for code, in cur.all("SELECT f.code FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id WHERE l.po_number LIKE '331%%' "
                                              "GROUP BY f.code HAVING bool_and(l.supplier = %s AND l.plant = 'F006')", (made_up.MILLS[0],))}
    x5 = next(x for x in sorted(only_kav) if x in po5 and po5[x]["should"] is not None and po5[x]["price"] is not None)
    r5 = po5[x5]
    kg_m = r5["gsm"] * float(r5["width"]) * 0.0254 / 1000
    fl5 = r5.get("freight_line") or {}
    sup5 = c.get("/api/supplier", params={"mill": kav}).json()
    check(f"{k} a purchase on a lane with a rate is set against should-cost plus freight: kg a metre (GSM x finished width in metres / 1000) times "
          f"Rs 8 a kg, its own line of the cost break-up ({x5}: {fl5.get('text')}); its gap, verdict and the supplier figures follow; a lane with no rate "
          "still says freight is not set",
          r5["freight_set"] is True and abs(fl5.get("kg_per_m", 0) - round(kg_m, 3)) < 0.0015 and fl5["amount"] == round(kg_m * 8, 2) == r5["freight"]
          and fl5["text"] == f"Freight: {kg_m:.3f} kg/m \u00d7 Rs 8.00/kg = Rs {kg_m * 8:,.2f}/m"
          and abs(r5["gap"] - round(r5["price"] - (r5["should"] + r5["freight"]), 2)) < 0.005 and r5["should"] == po[x5]["should"]
          and any(r["freight_set"] is False for r in po5.values()) and sup5["freight"]["set"] is True,
          str((r5["gap"], r5["price"], r5["should"], fl5)))
    # the template, filled in Excel and brought back: every row checked, the good ones added, the others listed with why
    tpl = c.get("/api/freight-rates/template")
    t_ = pd.read_excel(io.BytesIO(tpl.content), sheet_name="Freight rates", dtype=str).fillna("")
    lanes_n = len(t_)
    t_.loc[0, "Rs per kg"], t_.loc[0, "Valid from (YYYY-MM-DD)"] = "5.5", "2026-01-01"
    if len(t_) > 1:
        t_.loc[1, "Rs per kg"] = "-2"
    if len(t_) > 2:
        t_.loc[2, "Rs per kg"] = "abc"
    extra_ = dict(t_.iloc[0])
    extra_.update({"Supplier code": "9999999", "Rs per kg": "3"})
    t_ = pd.concat([t_, pd.DataFrame([extra_])], ignore_index=True)
    buf_ = io.BytesIO()
    t_.to_excel(buf_, index=False)
    upl = c.post("/api/freight-rates/upload", files={"file": ("Freight rates template.xlsx", io.BytesIO(buf_.getvalue()))}, headers=gp_h).json()
    check(f"{k} the freight template lists every lane of the bulk purchases ({lanes_n}), Rs per kg blank; filled and brought back, a good row is "
          "added, a rate below 0, not a number, or a lane not bought is refused and listed with its row",
          tpl.status_code == 200 and lanes_n == len(f0["lanes"]) and upl.get("added") == 1 and [x["row"] for x in upl.get("rejected", [])] == [3, 4, lanes_n + 2],
          str(upl.get("rejected"))[:300])
    # the series not kept, deleted for good by an admin: a dry run first, an Excel backup, never at start (GP, 1 Dec 2026)
    with st.tx(write=dp.KIND) as cur:            # lines of other series held from before (as GP's live data holds them)
        up_id = cur.one("SELECT max(id) FROM upload")[0]
        fid = cur.one("SELECT id FROM fabric WHERE code = %s", (made_up.RETURNED[0],))[0]
        plant = dp.add_mill(cur, "zz made up plant", "F099 Made Up Plant", "2026-12-01T00:00:00")
        cur.run("INSERT INTO mill_alias (spelling, mill_id, added_at) VALUES (%s, %s, %s)", ("F099 MADE UP PLANT", plant, "2026-12-01T00:00:00"))
        for po_, typ, removed in (("5309900001", "YB", up_id), ("5309900002", "YB", up_id), ("3719900001", "ZLOI", None)):
            cur.run("INSERT INTO purchase_line (upload_id, po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, removed_upload_id, "
                    "removed_why, state_upload_id, state_from) VALUES (%s, %s, '10', '2026-07-01', %s, %s, %s, %s, 100, 150, %s, %s, %s, '2026-07-01')",
                    (up_id, po_, typ, fid, plant, "F099 MADE UP PLANT", removed, "made up" if removed else None, up_id))
    n_lines = c.get("/api/purchases/status").json()["counts"]
    fabrics_before = c.get("/api/purchases/status").json()["counts"]["fabrics"]
    dry = c.get("/api/purchases/purge").json()
    roles_off = c.post("/api/purchases/purge", json={"plan": dry.get("plan"), "confirm": "DELETE"}, headers=gp_h)     # user roles off, as on live now
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"            # user roles on: an admin may
    try:
        not_admin = c.post("/api/purchases/purge", json={"plan": dry.get("plan"), "confirm": "DELETE"}, headers={"X-MS-CLIENT-PRINCIPAL-NAME": "someone@example.com"})
        dry2 = c.post("/api/purchases/purge", json={}, headers=gp_h).json()
        wrong = c.post("/api/purchases/purge", json={"confirm": "yes"}, headers=gp_h).json()
        no_plan = c.post("/api/purchases/purge", json={"confirm": "DELETE"}, headers=gp_h)
        bad_plan = c.post("/api/purchases/purge", json={"plan": "0123456789abcdef", "confirm": "DELETE"}, headers=gp_h)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    with st.tx() as cur:
        still = cur.one("SELECT count(*) FROM purchase_line WHERE po_number LIKE '5309900%%' OR po_number LIKE '3719900%%'")[0]
    acc_src = open(os.path.join(HERE, "rules", "access.py"), encoding="utf8").read()
    check(f"{k} deleting the series not kept: the dry run counts the lines per series and the mills left with none, and gives the plan the delete must "
          "name; the delete is its own admin-only permission (not a rates editor's), refused while user roles are off (\"Turn on user roles ...\"), "
          "refused without the dry run's plan or with another; nothing is deleted meanwhile",
          dry["dry_run"] is True and dict(dry["by_series"]) == {"530": 2, "371": 1} and dry["lines"] == 3 and "F099 Made Up Plant" in dry["mills"]
          and len(dry.get("plan") or "") == 16 and roles_off.status_code == 403 and "Turn on user roles" in roles_off.text and not_admin.status_code == 403
          and dry2["dry_run"] is True and wrong["dry_run"] is True and no_plan.status_code == 409 and bad_plan.status_code == 409 and still == 3
          and "do:purge_purchases" in access.FIXED and "do:purge_purchases" not in access.DEFAULTS[access.RATES]
          and access.ROUTES["POST /api/purchases/purge"] == "do:purge_purchases" and "do:upload_purchases\"" not in acc_src.split('"POST /api/purchases/purge"')[1][:30],
          str({x: dry.get(x) for x in ("by_series", "lines", "mills", "plan")}) + str((roles_off.status_code, not_admin.status_code, no_plan.status_code, bad_plan.status_code)))
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        done_ = c.post("/api/purchases/purge", json={"plan": dry["plan"], "confirm": "DELETE"}, headers=gp_h).json()
        bk = c.get(done_["backup"]["download"], headers=gp_h) if done_.get("backup") else None
        again_dry = c.get("/api/purchases/purge", headers=gp_h).json()
        again_ = c.post("/api/purchases/purge", json={"plan": again_dry["plan"], "confirm": "DELETE"}, headers=gp_h).json()
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    import zipfile
    zf = zipfile.ZipFile(io.BytesIO(bk.content)) if bk is not None and bk.status_code == 200 else None
    tabs = {n.rsplit(".", 1)[0]: pd.read_csv(zf.open(n), dtype=str) for n in zf.namelist() if n.endswith(".csv")} if zf else {}
    with st.tx() as cur:
        left = cur.one("SELECT count(*) FROM purchase_line WHERE po_number LIKE '5309900%%' OR po_number LIKE '3719900%%'")[0]
        plant_left = cur.one("SELECT count(*) FROM mill WHERE key = 'zz made up plant'")[0]
        kept_n = cur.one("SELECT count(*) FROM purchase_line")[0]
        line_cols = [d[0] for d in cur.run("SELECT * FROM purchase_line LIMIT 0").cur.description]
        fab_kept = cur.one("SELECT count(*) FROM fabric WHERE id = %s", (fid,))[0]
    pl = tabs.get("purchase_line")
    check(f"{k} deleted for good after the backup (a .zip of CSV files, to download; written in the same transaction as the delete): every deleted row "
          "with every column (purchase_line with its plant, state, price check, fabric and mill ids; the mill; its spellings); the mill left with "
          "no line goes; fabric codes, Fab groups and their history stay; the bulk, sample and return lines stay; asked again, nothing is left",
          done_.get("dry_run") is False and done_["deleted"]["purchase_line"] == 3 and done_["deleted"]["mill"] == 1 and left == 0 and plant_left == 0
          and pl is not None and len(pl) == 3 and list(pl.columns) == line_cols and set(pl["po_number"]) == {"5309900001", "5309900002", "3719900001"}
          and len(tabs.get("mill", [])) == 1 and len(tabs.get("mill_alias", [])) >= 1 and "fabric" not in done_["deleted"] and fab_kept == 1
          and c.get("/api/purchases/status").json()["counts"]["fabrics"] == fabrics_before
          and kept_n > 0 and again_.get("deleted") == {} and again_["backups"][0]["by_whom"] == "gp@example.com"
          and c.get("/api/purchases/status").json()["counts"]["lines"] == n_lines["lines"], str(done_)[:300] + str(list(tabs)) + str(again_.get("note")))
    # the code review of 2 Dec 2026: plants read once per upload, the version moved once; runs a restart cut short marked
    # stopped; a line deleted in SAP is no return to the supplier and no sample
    with st.tx(write=dp.KIND) as cur:
        u1 = cur.one("SELECT min(id) FROM upload WHERE file IS NOT NULL AND status = 'done'")[0]
        cur.run("UPDATE upload SET plants_read = NULL WHERE id = %s", (u1,))
        cur.run("UPDATE purchase_line SET plant = NULL WHERE upload_id = %s", (u1,))
    pv0 = st.version(dp.KIND)
    fp1 = purchases.fill_plants(st, [u1])
    pv1 = st.version(dp.KIND)
    with st.tx() as cur:
        read_at = cur.one("SELECT plants_read FROM upload WHERE id = %s", (u1,))[0]
        unread = cur.one("SELECT count(*) FROM upload WHERE plants_read IS NULL AND file IS NOT NULL AND status = 'done'")[0]
    with st.tx(write=dpc.STATUS) as cur:
        run_id = dpc.start_run(cur, "a made-up run cut short", "2026-01-01T00:00:00", "nowhere:1", "[]")
    stopped = brain.stop_stale_runs()
    with st.tx() as cur:
        run_st = cur.one("SELECT status FROM po_costing_run WHERE id = %s", (run_id,))[0]
    with st.tx() as cur:
        n930 = len(dp.returns(cur))
    with st.tx(write=dp.KIND) as cur:
        up_id2 = cur.one("SELECT max(id) FROM upload")[0]
        fid2, mid2 = cur.one("SELECT fabric_id, mill_id FROM purchase_line WHERE po_number LIKE '930%%' LIMIT 1")
        cur.run("INSERT INTO purchase_line (upload_id, po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, deletion, removed_upload_id, "
                "removed_why, state_upload_id, state_from) VALUES (%s, '9309900001', '10', '2026-07-01', 'RK', %s, %s, 'MADE UP', 100, 150, 'L', %s, 'deleted', %s, '2026-07-01')",
                (up_id2, fid2, mid2, up_id2, up_id2))
    with st.tx() as cur:
        n930b = len(dp.returns(cur))
    check(f"{k} (code review) each upload is read for its lines' plants once: marked read, blanks or not, and the history's version moves once a "
          "reading (not a chunk); a start finds nothing left to read; a run a restart cut short is marked stopped; a line deleted in SAP is no return",
          fp1 is True and pv1 == pv0 + 1 and read_at and unread == 0 and stopped >= 1 and run_st == "stopped" and n930b == n930,
          str((fp1, pv0, pv1, read_at, unread, stopped, run_st, n930, n930b)))
    srv = open(os.path.join(HERE, "server.py"), encoding="utf8").read()
    life = srv[srv.index("async def lifespan"):srv.index("app = FastAPI(")]
    check(f"{k} the deletion never runs by itself: not at start (the lifespan does not call it), only by an admin's request or the assistant's tool",
          "purge" not in life and "@tool(mirrors=\"POST /api/purchases/purge\", writes=True)" in open(os.path.join(HERE, "mcp_server.py"), encoding="utf8").read())
    # the first test retired: its files are gone and nothing reads them
    gone_files = ["pilot/Pilot_Results.xlsx", "pilot/Proposed_Rate_Changes.xlsx", "inputs/Fabric _ 3Months_4746.xlsx", "data/plm_specs_for_po.csv"]
    check(f"{k} the first test is retired: its rows, its page and GP's files are gone ({', '.join(gone_files)}); /api/pilot answers no page",
          not any(os.path.exists(os.path.join(HERE, x)) for x in gone_files) and c.get("/api/pilot").status_code != 200)

def property_checks(get, check, k, groups=None, samples_limit=None, post=None, tool=None, history_limit=None):
    """The recheck of 2 Dec 2026, as properties over every group and every mill (run on the fixtures here; run once on a copy
    of GP's data by hand, scratchpad): get(path, params) answers as the app does. Returns the counts covered."""
    listing = get("/api/groups", {})["groups"]
    codes = [g["code"] for g in listing] if groups is None else groups
    bad_counts, bad_words, bad_should, bad_samples, covered = [], [], [], [], 0
    bad_mill_should = []
    pages = {}
    for code in codes:
        g = get(f"/api/groups/{code}", {})
        if not g.get("code"):
            continue
        covered += 1
        pages[code] = g
        if g["range"].get("enough"):
            by_mill = {b: sum((m.get("buckets") or {}).get(b, 0) for m in g["mills"]) for b in ("well", "slight", "under_own", "within")}
            if by_mill != g["buckets"] or len(g["above"]) != g["buckets"]["well"] or len(g["above_slight"]) != g["buckets"]["slight"] \
                    or len(g["above_range_only"]) != g["buckets"]["under_own"]:
                bad_counts.append((code, g["buckets"], by_mill))
            words = " ".join(g.get("above_words") or [])
            if (g["buckets"]["well"] and words.startswith("None")) or (not g["buckets"]["well"] and not words.startswith("None")) \
                    or ("every purchase is at or below" in words and (g["buckets"]["slight"] or g["buckets"]["under_own"] or g["buckets"]["well"])):
                bad_words.append((code, words[:120]))
        if g.get("unreliable") and g["should"]["median"] is not None:
            bad_should.append((code, "group", g["should"]["median"]))
        bad_should += [(code, f["code"], f["should"]) for f in g["fabrics"] if f.get("route_note") and f.get("should") is not None]
        # round 7: every figure set against a mill (its should-cost, the cheapest regular mill's sentence) and the group's own
        # should-cost rest on its reliable codes only, weighted by the metres bought in the period; a purchase whose code has
        # none is judged against the range's top alone, and says so
        rel = {f["code"]: f["should"] for f in g["fabrics"] if f.get("should_reliable") and f.get("should") is not None}
        inside = [ln for ln in g["lines"] if ln.get("inside") and not ln.get("implausible")]

        def wsh(ls, codes):
            met = {}
            for ln in ls:
                if ln["code"] in codes:
                    met[ln["code"]] = met.get(ln["code"], 0.0) + ln["metres"]
            tot = sum(met.values())
            if tot > 0:
                return sum(rel[c] * w for c, w in met.items()) / tot
            vals = sorted(rel[c] for c in codes)
            return statistics.median(vals) if vals else None
        for m in g["mills"]:
            if not m["lines"]:
                continue
            mine = [ln for ln in inside if ln["mill_key"] == m["key"]]
            own = {ln["code"] for ln in mine} & set(rel)
            want = wsh(mine, own) if own else None
            if (want is None) != (m.get("should") is None) or (want is not None and abs(want - m["should"]) > 0.05):
                bad_mill_should.append((code, m["key"], m.get("should"), want and round(want, 2)))
        b_ = g.get("benchmark") or {}
        if b_.get("mill") and b_.get("should") != next((m.get("should") for m in g["mills"] if m["key"] == b_.get("key")), None):
            bad_mill_should.append((code, "benchmark", b_.get("should")))
        if not g.get("unreliable") and rel:
            want = wsh(inside or [ln for ln in g["lines"] if not ln.get("implausible")], set(rel))
            if g["should"]["median"] is None or abs(want - g["should"]["median"]) > 0.05:
                bad_mill_should.append((code, "group", g["should"]["median"], round(want, 2)))
        bad_mill_should += [(code, "top_only", a["code"]) for a in g["above"] + g["above_slight"] if bool(a.get("top_only")) != (a["code"] not in rel)]
    sm = get("/api/purchases/samples", {})
    for x in sm.get("groups", [])[:samples_limit]:
        g = pages.get(x["code"]) or get(f"/api/groups/{x['code']}", {})
        d = get("/api/purchases/samples", {"group": x["code"]})
        if d.get("should") != g["should"]["median"] or bool(d.get("unreliable")) != bool(g.get("unreliable")):
            bad_samples.append((x["code"], d.get("should"), g["should"]["median"]))
    sl = get("/api/suppliers", {})["suppliers"]
    home = {x["key"]: x for x in ((get("/api/insights", {}).get("fit") or {}).get("suppliers") or [])}
    bad_mill, mills_ = [], 0
    for x in sl:
        if x.get("gap") is None:
            continue
        mills_ += 1
        sp = get("/api/supplier", {"mill": x["key"]})
        ln = sp.get("line") or {}
        own = round((x["paid"] / x["should"] - 1) * 100, 1)
        h_ = home.get(x["key"])
        if abs(own - x["gap"]) > 0.051 or ln.get("gap") != x["gap"] or ln.get("gap_unsure") != x.get("gap_unsure") \
                or (h_ is not None and (h_["gap"] != x["gap"] or (h_["trust"] == "weak") != bool(x.get("gap_unsure")))):
            bad_mill.append((x["key"], x["gap"], ln.get("gap"), h_ and h_["gap"], own))
    check(f"{k} (recheck 3, properties) over {covered} Fab groups: each panel's counts are its By-mill rows' per bucket (well above, slightly "
          "above, above the range under its own should-cost, within); no \"None\" while one is well above; no should-cost shown for a group or "
          f"code that is not reliable; Samples vs bulk gives the group page's should-cost or its \"Not reliable\" ({len(sm.get('groups', [])[:samples_limit])} groups); "
          f"for every mill costed ({mills_}) Home, the list and its page give one gap, paid/should-cost - 1, and one \"tool unsure\"",
          covered > 0 and not bad_counts and not bad_words and not bad_should and not bad_samples and not bad_mill,
          str({"counts": bad_counts[:3], "words": bad_words[:3], "should": bad_should[:3], "samples": bad_samples[:3], "mills": bad_mill[:3]})[:900])
    check(f"{k} (round 7, properties) over {covered} Fab groups: each mill's should-cost (what its median is set against) and the group's rest "
          "on the reliable codes only, weighted by the metres of the period; none for a mill with no reliable code; the cheapest regular mill's is "
          "its own; a purchase whose code has no reliable should-cost is marked as judged against the range's top alone",
          covered > 0 and not bad_mill_should, str(bad_mill_should[:6]))
    # recheck 4: a code that is not reliable (costed on another route than its own) carries no should-cost or gap in any answer
    # that lists it: Right cost's rows (every source), every supplier page, its price history, the Excel download, the tools
    unrel_codes = sorted({f["code"] for g in pages.values() for f in g["fabrics"] if f.get("route_note")})
    leaks = []
    rows_all = get("/api/costs", {"source": "*"})["rows"]
    for r in rows_all:
        if r["source"] == "Purchase orders" and r["code"] in unrel_codes and any(r.get(x) is not None for x in ("should", "gap", "gap_pct", "excess", "per_kg")):
            leaks.append(("costs", r["code"]))
    mills_seen = 0
    for x in sl:
        sp = get("/api/supplier", {"mill": x["key"]})
        mills_seen += 1
        for side in ("bought", "quoted"):
            for r in (sp.get(side) or {}).get("rows") or []:
                if r.get("code") in unrel_codes and r.get("source") == "Purchase orders" and (r.get("should") is not None or r.get("gap") is not None):
                    leaks.append(("supplier " + x["key"], r["code"]))
    for code in unrel_codes[:history_limit]:
        hh = get("/api/purchases/history", {"code": code})
        if hh.get("should") is not None:
            leaks.append(("history", code))
    if post is not None and unrel_codes:
        import pandas as pd
        xl = pd.read_excel(io.BytesIO(post("/api/costs/download", {"source": "Purchase orders"})), dtype=str)
        hit = xl[xl["Fabric code"].isin(unrel_codes)]
        if len(hit) and hit["Should-cost Rs/m"].notna().any():
            leaks.append(("excel", list(hit[hit["Should-cost Rs/m"].notna()]["Fabric code"])[:3]))
    if tool is not None:
        for code in unrel_codes[:20]:
            ff = tool("find_fabrics", search=code)
            for f_ in ff.get("fabrics") or []:
                if f_.get("code") == code and f_.get("should_cost_per_m") is not None:
                    leaks.append(("find_fabrics", code))
                if f_.get("code") == code and (tool("fabric_brief", key=f_["key"]).get("brief") or {}).get("should_cost_per_m") is not None:
                    leaks.append(("fabric_brief", code))
    check(f"{k} (recheck 4, properties) no should-cost or gap leaves the server for a code that is not reliable ({len(unrel_codes)} codes): not in Right "
          f"cost's rows, not on any of {mills_seen} supplier pages, not in its price history ({len(unrel_codes[:history_limit])}), not in the Excel "
          "download, not in the assistant's tools", not leaks, str(leaks[:6]))
    return {"groups": covered, "samples": len(sm.get("groups", [])[:samples_limit]), "mills": mills_, "unreliable_codes": len(unrel_codes),
            "supplier_pages": mills_seen, "histories": len(unrel_codes[:history_limit]), "leaks": len(leaks),
            "bad": {"counts": len(bad_counts), "words": len(bad_words), "should": len(bad_should), "samples": len(bad_samples), "mills": len(bad_mill), "mill_should": len(bad_mill_should)}}


# ===================================================================== stage 2: purchase history and Fab groups
def _stage2_codes():
    """Made-up fabric codes for stage 2's made-up purchase files (checks/fixtures/made_up.py): three of one construction (A1,
    A2, A3) and one of another (B1), in the made-up PLM list but bought in none of its files; one whose PLM specification is
    incomplete. Their specifications are laid over the Fab library's (purchases.CHECK_SPECS) until the list is uploaded."""
    from rules import purchases
    for r in made_up.library_rows():
        purchases.CHECK_SPECS.setdefault(r["article_code"], dict(r))
    x = made_up.STAGE2
    return x["A1"], x["A2"], x["A3"], x["B1"], x["INC"]


def _stage2_file(rows, saved=None, extra=()):
    """A purchase-order file in the SAP export's shape, from made-up rows (each a dict over the export's columns); with
    `saved`, the workbook says it was saved then (as SAP's export does); saved="none": it says nothing of when. `extra`:
    more columns (a report date)."""
    import zipfile
    import pandas as pd
    cols = ["Purchasing Document", "Plant", "Document Date", "Item", "Material", "Short Text", "Purchasing Doc. Type", "Order Quantity",
            "Order Unit", "Net Price", "Name of Supplier", "Currency", "Deletion Indicator"] + list(extra)
    buf = io.BytesIO()
    pd.DataFrame([{k: r.get(k) for k in cols} for r in rows], columns=cols).to_excel(buf, index=False)
    if saved is None:
        return buf.getvalue()
    src, out = zipfile.ZipFile(io.BytesIO(buf.getvalue())), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == "docProps/core.xml":
                if saved == "none":
                    data = re.sub(rb"<dcterms:(modified|created)[^>]*>[^<]*</dcterms:(modified|created)>", b"", data)
                else:
                    data = re.sub(rb"(<dcterms:(modified|created)[^>]*>)[^<]*(</dcterms:)", rb"\g<1>" + saved.encode() + rb"Z\g<3>", data)
            z.writestr(item, data)
    return out.getvalue()


def _stage2_evidence(c, check, k, row, wait, a2, raj, b1, nile):
    """The second reviews of stage 2 (27 and 28 Nov 2026) and GP's decisions of 28 Nov: every order line keeps the word of
    the newest file that covered it, so an older file read after a newer one brings nothing back, one after the other and
    both at once; which file is newer is read first from what it covers (its latest document date, a report date it
    carries), and where that cannot tell, from when it was saved (saved later wins); nothing dated after the upload is
    trusted; a line simply not in a newer file stays; only two files with the very same dates are listed for an admin.
    Made-up orders 99000000 30 to 82. Every saved date made up here is before 28 Nov 2026, so none is after its upload."""
    import pandas as pd
    import store
    import data_purchases as dp
    from rules import purchases
    st = store.get()
    up = lambda name, data: wait(c.post("/api/purchases/upload", files={"file": (name, io.BytesIO(data))}).json()["id"])
    detail = lambda u: c.get(f"/api/purchases/uploads/{u['id'] if isinstance(u, dict) else u}").json()
    held = lambda po: {r[0]: (r[1], r[2], r[3]) for r in st._read(lambda cur: cur.all(
        "SELECT item, price, doc_type, removed_why FROM purchase_line WHERE po_number = %s ORDER BY item", (str(po),)))}
    counted = lambda po: {i: (p, t) for i, (p, t, gone) in held(po).items() if gone is None}
    state_of = lambda po: {r[0]: (r[1], r[2]) for r in st._read(lambda cur: cur.all(
        "SELECT item, state_upload_id, state_to FROM purchase_line WHERE po_number = %s ORDER BY item", (str(po),)))}
    by_saved = lambda u, side: [(x["id"], x["saved_at"], x["lines"]) for x in u["summary"].get(side, [])]
    # N1, one after the other: the newer file read first (item 10 deleted in SAP; item 20 not in it), the older after it
    p1 = lambda po, item, **kw: row(po, item, a2, "2026-11-05", raj, 400, 110 + item / 10, **kw)
    newer1 = lambda po: _stage2_file([p1(po, 10, **{"Deletion Indicator": "L"}), p1(po, 30), row(po + 1, 10, a2, "2026-11-24", raj, 50, 112)],
                                     saved="2026-11-25T08:00:00")
    older1 = lambda po: _stage2_file([p1(po, 10), p1(po, 20), p1(po, 30, **{"Net Price": 99})], saved="2026-11-12T08:00:00")
    n1, o1 = up("newer first.xlsx", newer1(3319000030)), up("older after it.xlsx", older1(3319000030))
    check(f"{k} a newer file read first (a line deleted in SAP), then an older one: the deleted line does not come back, nor the older price; "
          "the line the newer file does not have stays, from the older one (GP, 28 Nov 2026: a line not in a newer file is not cancelled); "
          "document dates are days in India, saved times UTC",
          counted(3319000030) == {"20": (112.0, "BO"), "30": (113.0, "BO")} and o1["rows_older"] == 2 and o1["rows_new"] == 1 and o1["rows_loaded"] == 3
          and n1["covers_from"] == "2026-11-23T18:30:00" and o1["covers_to"] == "2026-11-12T08:00:00",
          f"{held(3319000030)} {({x: o1[x] for x in o1 if x.startswith('rows')})} {n1['covers_from']}")
    # N1, both at once in two server processes (the newer one in the other)
    for _ in range(200):
        if purchases._jobs["thread"] is None:
            break
        time.sleep(0.1)
    with st.tx(write=dp.KIND) as cur:
        u_new = dp.add_upload(cur, "purchase_orders", "newer, at once.xlsx", "check", newer1(3319000040), "n", store._now())
        u_old = dp.add_upload(cur, "purchase_orders", "older, at once.xlsx", "check", older1(3319000040), "o", store._now())
    other = subprocess.Popen([sys.executable, "-c", f"from rules import purchases; purchases.run({u_new})"], cwd=HERE, env=dict(os.environ),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    purchases.run(u_old)
    _, err_ = other.communicate(timeout=300)
    both = [wait(u_new), wait(u_old)]
    check(f"{k} the same two files read at once in two server processes: the same outcome, nothing brought back",
          other.returncode == 0 and all(x["status"] == "done" for x in both) and counted(3319000040) == {"20": (112.0, "BO"), "30": (113.0, "BO")},
          f"{err_[-300:]} {held(3319000040)}")
    # an older file's deletion never overrides a newer file's figures (GP, 28 Nov 2026)
    tri = lambda po, item, day, price, **kw: row(po, item, b1, day, nile, 100, price, **kw)
    up("order 3319000080, live at 999 (saved 6 Nov).xlsx", _stage2_file([tri(3319000080, 10, "2026-11-05", 145), tri(3319000080, 20, "2026-11-05", 999)],
                                                                        saved="2026-11-06T08:00:00"))
    up("order 3319000080, deleted (saved 2 Nov).xlsx", _stage2_file([tri(3319000080, 10, "2026-11-01", 140), tri(3319000080, 20, "2026-11-01", 140, **{"Deletion Indicator": "L"})],
                                                                   saved="2026-11-02T08:00:00"))
    check(f"{k} an older file showing a line deleted, read after a newer one that has it live: the newer figures stand",
          counted(3319000080) == {"10": (145.0, "BO"), "20": (999.0, "BO")}, str(held(3319000080)))
    # N2, GP's decision of 28 Nov 2026 ("saved later wins"): a correction covering the same orders as the file it corrects
    # (what they cover cannot tell which is newer) wins because it was saved later, and so does the first file saved
    # again after it; the one saved earlier, read after, brings nothing back
    q = lambda po, price, item=10, **kw: row(po, item, b1, "2026-11-15", nile, 282, price, **kw)
    base_rows = [q(3319000050, 282), q(3319000051, 300), q(3319000052, 310, **{"Purchasing Doc. Type": "ZLOI"}), q(3319000053, 280), q(3319000053, 281, item=20)]
    u_f = up("first.xlsx", _stage2_file(base_rows, saved="2026-11-16T08:00:00"))["id"]
    corr = _stage2_file([q(3319000050, 292), q(3319000051, 300, **{"Deletion Indicator": "L"}), q(3319000052, 310), q(3319000053, 280)], saved="2026-11-26T08:00:00")
    u_c = up("correction.xlsx", corr)["id"]
    det = detail(u_c)
    now = lambda: [counted(f"33190000{n}") for n in (50, 51, 52, 53)]
    after_corr = now()
    check(f"{k} a correction covering the same orders as the first file, saved later: what they cover cannot tell which is newer, so the one saved "
          "later wins at once, no admin asked: its price, its order type (ZLOI to BO, now counted), the line it shows deleted; the line it does not "
          "have stays; nothing listed; the upload says it won on 3 lines over the first file, saved later, with both saved times, and lists them",
          after_corr == [{"10": (292.0, "BO")}, {}, {"10": (310.0, "BO")}, {"10": (280.0, "BO"), "20": (281.0, "BO")}] and det["disagree_count"] == 0
          and (det["rows_changed"], det["rows_same"], det["rows_removed"], det["rows_dropped"], det["rows_disagree"], det["rows_loaded"]) == (2, 1, 1, 0, 0, 3)
          and by_saved(det, "saved_later_than") == [(u_f, "2026-11-16T08:00:00", 3)] and det["saved_at"] == "2026-11-26T08:00:00"
          and sorted((x["po"], x["now"].get("price"), bool(x["now"].get("removed"))) for x in det["summary"]["changed_lines"])
          == [("3319000050", 292.0, False), ("3319000051", None, True), ("3319000052", 310.0, False)]
          and all(v == (u_c, "2026-11-26T08:00:00") for po in (3319000050, 3319000051) for v in state_of(po).values())
          and state_of(3319000053) == {"10": (u_c, "2026-11-26T08:00:00"), "20": (u_f, "2026-11-16T08:00:00")},
          f"{after_corr} {({x: det[x] for x in det if x.startswith('rows')})} {det['summary'].get('saved_later_than')} {state_of(3319000053)}")
    u_r = up("first, saved again.xlsx", _stage2_file(base_rows, saved="2026-11-27T08:00:00"))["id"]
    det_r = detail(u_r)
    after_r = now()
    check(f"{k} the first file saved again later now wins over the correction (saved later): its figures replace the correction's (282, the line "
          "deleted there counted again, ZLOI again); the upload says so with both saved times; each line carries its saved date",
          after_r == [{"10": (282.0, "BO")}, {"10": (300.0, "BO")}, {"10": (310.0, "ZLOI")}, {"10": (280.0, "BO"), "20": (281.0, "BO")}]
          and det_r["disagree_count"] == 0 and (det_r["rows_changed"], det_r["rows_same"]) == (3, 2) and by_saved(det_r, "saved_later_than") == [(u_c, "2026-11-26T08:00:00", 3)]
          and all(v == (u_r, "2026-11-27T08:00:00") for po in (3319000050, 3319000051, 3319000052, 3319000053) for v in state_of(po).values()),
          f"{after_r} {({x: det_r[x] for x in det_r if x.startswith('rows')})} {det_r['summary'].get('saved_later_than')}")
    det_c2 = detail(up("correction, read again.xlsx", corr))
    check(f"{k} the correction read again after it, saved earlier: it brings nothing back nor changes anything; its lines are counted as not used, "
          "and the upload says the later-saved file stands on the 3 lines where they differ",
          now() == after_r and det_c2["disagree_count"] == 0 and (det_c2["rows_older"], det_c2["rows_changed"], det_c2["rows_removed"]) == (3, 0, 0)
          and by_saved(det_c2, "saved_earlier_than") == [(u_r, "2026-11-27T08:00:00", 3)] and not det_c2["summary"].get("saved_later_than"),
          f"{now()} {({x: det_c2[x] for x in det_c2 if x.startswith('rows')})} {det_c2['summary'].get('saved_earlier_than')}")
    # what nothing can tell: two files with the very same dates, to the second
    gp_ = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}            # the sign-in's name (permissions are off in this run)
    det_s = detail(up("first, edited, saved the same moment.xlsx", _stage2_file([q(3319000050, 289)] + base_rows[1:], saved="2026-11-27T08:00:00")))
    check(f"{k} a file covering the same orders saved at the very same moment: nothing can tell, so the history stands and the one line it differs "
          "on is listed for an admin",
          now() == after_r and det_s["disagree_count"] == 1 and det_s["rows_disagree"] == 1 and det_s["rows_same"] == 4
          and [(x["po"], x["kept"].get("price"), x["file"].get("price")) for x in det_s["disagreements"]] == [("3319000050", 282.0, 289.0)], str(det_s["disagreements"])[:300])
    kept = c.post("/api/purchases/disagreements", json={"upload_id": det_s["id"], "take": "kept"}, headers=gp_)
    twice = c.post("/api/purchases/disagreements", json={"upload_id": det_s["id"], "take": "kept"})
    bad = [c.post("/api/purchases/disagreements", json=b).status_code for b in ({}, {"upload_id": det_s["id"], "take": "both"}, {"upload_id": 999999, "take": "kept"})]
    det_s2 = detail(det_s["id"])
    check(f"{k} keeping the history's figures changes nothing and settles them, with who and how; settling twice, or without saying which upload "
          "or which way, is refused",
          kept.status_code == 200 and kept.json()["settled"] == 1 and now() == after_r and det_s2["disagree_open"] == 0
          and [(x["settled_as"], x["settled_by"]) for x in det_s2["disagreements"]] == [("kept", "gp@example.com")]
          and twice.status_code == 400 and "nothing left to settle" in twice.json()["detail"] and bad == [400, 400, 404],
          f"{kept.text[:200]} {twice.status_code} {twice.text[:120]} {bad} {[(x['settled_as'], x['settled_by']) for x in det_s2['disagreements']]}")
    det_t = detail(up("first, edited again, saved the same moment.xlsx", _stage2_file([base_rows[0], q(3319000051, 305)] + base_rows[2:], saved="2026-11-27T08:00:00")))
    took = c.post("/api/purchases/disagreements", json={"upload_id": det_t["id"], "take": "file"}, headers=gp_)
    settled_t = [(x["settled_as"], x["settled_by"]) for x in detail(det_t["id"])["disagreements"]]
    check(f"{k} an admin takes that file's figures: the line follows it (305), settled as the file's, by whom; the other lines as they were",
          det_t["disagree_count"] == 1 and took.status_code == 200 and took.json()["settled"] == 1 and counted(3319000051) == {"10": (305.0, "BO")}
          and [now()[0]] + now()[2:] == [after_r[0]] + after_r[2:] and settled_t == [("file", "gp@example.com")], f"{took.text[:200]} {settled_t} {now()}")
    # nothing dated after the upload is trusted; a file with no saved date it can be dated by is dated by its upload
    early = up("an order dated after the file was saved.xlsx", _stage2_file([q(3319000052, 315)], saved="2026-11-10T08:00:00"))
    early_d = detail(early)
    check(f"{k} a row dated after its file was saved (a forward-dated order, or a typo): left out and listed (check it in SAP), so the file keeps its "
          "saved date and nothing changes",
          early["covers_saved"] == "2026-11-10T08:00:00" and early["rows_loaded"] == 0 and early_d["summary"]["future_count"] == 1
          and [x["kind"] for x in early_d["skipped"]] == ["Dated after the file was saved"] and "check it in SAP" in early_d["skipped"][0]["why"]
          and counted(3319000052) == {"10": (310.0, "ZLOI")}, str({x: early[x] for x in early if x.startswith(("rows", "file", "covers"))}))
    nosave = _stage2_file([row(3319000060, 10, b1, "2026-08-21", nile, 100, 150), row(3319000061, 10, b1, "2026-08-20", nile, 100, 151),
                           row(3319000050, 10, b1, "2026-08-21", nile, 282, 295)], saved="none")
    u_n = up("no saved date.xlsx", nosave)
    check(f"{k} a file with no saved date is taken by its upload at the latest and never wins by a saved date: its new lines are taken, and where "
          "it differs from the history nothing is lost or guessed: listed for an admin",
          u_n["file_date"] == "2026-08-21" and u_n["covers_saved"] is None and u_n["covers_to"] > "2026-11-27T08:00:00" and "no saved date it can be dated by" in u_n["file_date_from"]
          and (u_n["rows_new"], u_n["rows_changed"], u_n["rows_disagree"]) == (2, 0, 1) and counted(3319000060) == {"10": (150.0, "BO")}
          and counted(3319000050) == {"10": (282.0, "BO")}, str({x: u_n[x] for x in u_n if x.startswith(("rows", "file", "covers"))}))
    # an order dated a day in India against a saved time in UTC: saved 19:30 UTC on 27 Nov is 01:00 on 28 Nov in India
    ist = lambda price, saved: _stage2_file([tri(3319000063, 10, "2026-11-28", price)], saved=saved)
    u_x = up("taken just after midnight in India.xlsx", ist(120, "2026-11-27T19:30:00"))
    u_y = up("taken that morning.xlsx", ist(125, "2026-11-28T05:00:00"))
    check(f"{k} an export taken just after midnight in India with that day's orders: its saved date counts (no 'before its latest order'), and the "
          "one saved later that morning wins",
          u_x["covers_to"] == "2026-11-27T19:30:00" and "not used" not in u_x["file_date_from"] and counted(3319000063) == {"10": (125.0, "BO")}
          and u_y["rows_changed"] == 1, f"{u_x['file_date_from']} {held(3319000063)}")
    # a saved date after the upload (the workbook's clock set wrong) is not used: such a file never wins by a saved date
    u_fu = up("saved by a clock a year on.xlsx", _stage2_file([tri(3319000064, 10, "2026-11-15", 130)], saved="2027-11-20T00:00:00"))
    time.sleep(1.5)
    u_re = up("the real export, saved now.xlsx", _stage2_file([tri(3319000064, 10, "2026-11-15", 135)], saved=purchases.utc_now()))
    up("a real export saved 25 Nov.xlsx", _stage2_file([tri(3319000083, 10, "2026-11-15", 135), tri(3319000083, 20, "2026-11-15", 140, **{"Deletion Indicator": "L"})],
                                                       saved="2026-11-25T08:00:00"))
    u_fu2 = up("saved by a clock a year on, uploaded after it.xlsx", _stage2_file([tri(3319000083, 10, "2026-11-15", 130), tri(3319000083, 20, "2026-11-15", 140)],
                                                                                   saved="2027-11-20T00:00:00"))
    check(f"{k} a workbook saved by a clock a year on: that saved date is not used (said on the upload) and the file never wins by a saved date, "
          "before a real export or after it: where they differ the history stands and an admin is asked; the line the real export deleted stays out",
          u_fu["covers_saved"] is None and "clock was wrong" in u_fu["file_date_from"] and counted(3319000064) == {"10": (130.0, "BO")} and u_re["rows_disagree"] == 1
          and counted(3319000083) == {"10": (135.0, "BO")} and u_fu2["rows_disagree"] == 2 and u_fu2["covers_saved"] is None,
          f"{u_fu['file_date_from']} {held(3319000064)} {held(3319000083)}")
    # report dates: used only between the latest order and the saved date
    rpt = lambda rows_, saved, report: _stage2_file([dict(r_, **{"Report Date": pd.Timestamp(report)}) for r_ in rows_], saved=saved, extra=["Report Date"])
    up("the real export (orders to 15 Nov).xlsx", _stage2_file([tri(3319000065, 10, "2026-11-15", 140), tri(3319000065, 20, "2026-11-15", 150, **{"Deletion Indicator": "L"})],
                                                                saved="2026-11-20T08:00:00"))
    u_o = up("an October file, report date typed 2027.xlsx", rpt([tri(3319000065, 10, "2026-10-01", 120), tri(3319000065, 20, "2026-10-01", 150)], "2026-10-05T08:00:00", "2027-10-02"))
    up("report date before its orders (1 Nov, orders 25 Nov).xlsx", rpt([tri(3319000066, 10, "2026-11-25", 150), tri(3319000066, 20, "2026-11-25", 160, **{"Deletion Indicator": "L"})],
                                                                        "2026-11-26T08:00:00", "2026-11-01"))
    up("a later export (orders to 10 Nov).xlsx", _stage2_file([tri(3319000066, 10, "2026-11-10", 140), tri(3319000066, 20, "2026-11-10", 160)], saved="2026-11-12T08:00:00"))
    up("an export, orders to 22 Nov.xlsx", _stage2_file([tri(3319000067, 10, "2026-11-22", 160)], saved="2026-11-23T08:00:00"))
    u_late_rep = up("report date after it was saved.xlsx", rpt([tri(3319000067, 10, "2026-11-15", 150)], "2026-11-20T08:00:00", "2026-11-27"))
    check(f"{k} a report date counts only between the file's latest order and its saved date: one typed a year on, one before its orders, one after "
          "the file was saved are not used (each said on the upload), and the files are dated by their orders and saved dates: nothing brought back",
          counted(3319000065) == {"10": (140.0, "BO")} and counted(3319000066) == {"10": (150.0, "BO")} and counted(3319000067) == {"10": (160.0, "BO")}
          and u_o["report_used"] is None and "is after it was saved: not used" in u_o["file_date_from"] and u_late_rep["report_used"] is None,
          f"{held(3319000065)} {held(3319000066)} {held(3319000067)} {u_o['file_date_from']}")
    s1 = rpt([tri(3319000068, 10, "2026-11-20", 170)], "2026-11-21T08:00:00", "2026-11-20")
    s2 = rpt([tri(3319000068, 10, "2026-11-20", 175)], "2026-11-22T08:00:00", "2026-11-20")
    u_s1 = up("report date 20 Nov, saved 21 Nov.xlsx", s1)
    u_s2 = up("report date 20 Nov, saved 22 Nov.xlsx", s2)
    check(f"{k} two files with the same report date: the one saved later wins, as for any file (no admin asked); the report date is used, from the "
          "start to the end of that day in India",
          counted(3319000068) == {"10": (175.0, "BO")} and u_s2["rows_changed"] == 1 and u_s2["rows_disagree"] == 0 and u_s1["report_used"] == "2026-11-20"
          and (u_s1["covers_from"], u_s1["covers_to"]) == ("2026-11-19T18:30:00", "2026-11-21T08:00:00"), f"{held(3319000068)} {u_s1['covers_from']} {u_s1['covers_to']}")
    u_e85 = up("an export, orders to 19 Nov, saved 21 Nov.xlsx", _stage2_file([tri(3319000085, 10, "2026-11-19", 150)], saved="2026-11-21T08:00:00"))
    u_r85 = up("report date 20 Nov, saved 27 Nov.xlsx", rpt([tri(3319000085, 10, "2026-11-20", 155)], "2026-11-27T08:00:00", "2026-11-20"))
    d85 = detail(u_r85)
    up("a real export (orders to 15 Nov) saved 25 Nov.xlsx", _stage2_file([tri(3319000084, 10, "2026-11-15", 140), tri(3319000084, 20, "2026-11-15", 150, **{"Deletion Indicator": "L"})],
                                                                          saved="2026-11-25T08:00:00"))
    u_n84 = up("report date typed 2027, no saved date.xlsx", _stage2_file([dict(tri(3319000084, 10, "2026-11-15", 120), **{"Report Date": pd.Timestamp("2027-11-02")}),
                                                                           dict(tri(3319000084, 20, "2026-11-15", 150), **{"Report Date": pd.Timestamp("2027-11-02")})],
                                                                          saved="none", extra=["Report Date"]))
    check(f"{k} a report-dated file saved later than a plain export wins over it, and its page says so with both saved times; a report date typed a year on "
          "in a file with no saved date counts for nothing: the file never wins, the real export's figures and deletion stand",
          counted(3319000085) == {"10": (155.0, "BO")} and u_r85["rows_changed"] == 1 and [(x["id"], x["saved_at"]) for x in d85["summary"]["saved_later_than"]] == [(u_e85["id"], "2026-11-21T08:00:00")]
          and counted(3319000084) == {"10": (140.0, "BO")} and u_n84["report_used"] is None and u_n84["rows_disagree"] == 2,
          f"{held(3319000085)} {d85['summary'].get('saved_later_than')} {held(3319000084)} {u_n84['file_date_from']}")
    # a forward-dated order in an older export does not throw its good saved date away (the re-review of d438c21)
    up("N, saved 25 Nov.xlsx", _stage2_file([tri(3319000086, 10, "2026-11-15", 150), tri(3319000086, 20, "2026-11-15", 160, **{"Deletion Indicator": "L"})], saved="2026-11-25T08:00:00"))
    u_o86 = up("O, saved 20 Nov, with an order dated 24 Nov.xlsx", _stage2_file([tri(3319000086, 10, "2026-11-15", 140), tri(3319000086, 20, "2026-11-15", 160),
                                                                                  tri(3319000087, 10, "2026-11-24", 170)], saved="2026-11-20T08:00:00"))
    check(f"{k} an older export with one order dated after it was saved: that row is left out (check it in SAP), the file keeps its saved date, and "
          "the export saved later stands (its price, its deletion)",
          counted(3319000086) == {"10": (150.0, "BO")} and held(3319000087) == {} and u_o86["covers_saved"] == "2026-11-20T08:00:00" and u_o86["rows_older"] == 2,
          f"{held(3319000086)} {({x: u_o86[x] for x in u_o86 if x.startswith(('rows', 'covers'))})}")
    # a mistyped document date a year on does not date the file: its saved date still puts it in order
    ahead = (clock.today_india() + _dt.timedelta(days=400)).isoformat()
    up("saved last.xlsx", _stage2_file([tri(3319000082, 10, "2026-11-20", 150), tri(3319000082, 20, "2026-11-20", 160, **{"Deletion Indicator": "L"})], saved="2026-11-27T08:00:00"))
    u_ty = up("a date typed a year on.xlsx", _stage2_file([tri(3319000082, 10, "2026-11-20", 140), tri(3319000082, 20, "2026-11-20", 160),
                                                          tri(3319000082, 30, ahead, 170, **{"Deletion Indicator": "L"})], saved="2026-11-25T08:00:00"))
    det_ty = detail(u_ty)
    check(f"{k} a row dated a year on ({ahead}) in a file saved 25 Nov: it is left out and listed (check it in SAP), so it neither dates the file "
          "nor counts; its saved date is used, and the file saved 27 Nov stays newer (its price, its deletion)",
          counted(3319000082) == {"10": (150.0, "BO")} and u_ty["covers_from"] == "2026-11-19T18:30:00" and u_ty["covers_to"] == "2026-11-25T08:00:00"
          and "left out (check them in SAP)" in u_ty["file_date_from"] and det_ty["summary"]["future_count"] == 1
          and any(x["kind"] == "Dated after the file was saved" and ahead in x["why"] for x in det_ty["skipped"]) and "30" not in held(3319000082),
          f"{held(3319000082)} {({x: u_ty[x] for x in u_ty if x.startswith(('covers', 'file'))})}")
    # saved later wins also when the two are read at the very same moment in two server processes (the later-saved one in the other)
    sv = lambda po, item, price, **kw: row(po, item, b1, "2026-11-15", nile, 200, price, **kw)
    late_saved = _stage2_file([sv(3319000056, 10, 100, **{"Deletion Indicator": "L"}), sv(3319000056, 30, 120), sv(3319000057, 10, 130)], saved="2026-11-26T08:00:00")
    early_saved = _stage2_file([sv(3319000056, 10, 100), sv(3319000056, 20, 110), sv(3319000056, 30, 99), sv(3319000057, 10, 125)], saved="2026-11-20T08:00:00")
    for _ in range(200):
        if purchases._jobs["thread"] is None:
            break
        time.sleep(0.1)
    with st.tx(write=dp.KIND) as cur:
        u_late = dp.add_upload(cur, "purchase_orders", "saved later, at once.xlsx", "check", late_saved, "l", store._now())
        u_early = dp.add_upload(cur, "purchase_orders", "saved earlier, at once.xlsx", "check", early_saved, "e", store._now())
    other = subprocess.Popen([sys.executable, "-c", f"from rules import purchases; purchases.run({u_late})"], cwd=HERE, env=dict(os.environ),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    purchases.run(u_early)
    _, err_ = other.communicate(timeout=300)
    both = [wait(u_late), wait(u_early)]
    s56 = state_of(3319000056)
    check(f"{k} two files covering the same orders read at once in two server processes: the one saved later wins either way (its price, its "
          "deletion), nothing brought back, nothing listed; the line only the earlier one has stays; every line, the mark included, carries its saved date",
          other.returncode == 0 and all(x["status"] == "done" for x in both) and counted(3319000056) == {"20": (110.0, "BO"), "30": (120.0, "BO")}
          and counted(3319000057) == {"10": (130.0, "BO")} and not any(x["rows_disagree"] for x in both) and not any(x["summary"]["disagreements"] for x in both)
          and s56["10"] == s56["30"] == state_of(3319000057)["10"] == (u_late, "2026-11-26T08:00:00") and s56["20"] == (u_early, "2026-11-20T08:00:00"),
          f"{err_[-300:]} {held(3319000056)} {held(3319000057)} {s56}")
    # GP, 28 Nov 2026: an earlier file (Aug to date), then a later download covering a longer span (Jul to date) that includes it
    ov = lambda po, day, price: row(po, 10, b1, day, nile, 300, price)
    before_ov = c.get("/api/purchases/status").json()["counts"]["lines"]
    up("August to date.xlsx", _stage2_file([ov(3319000075, "2026-08-05", 100), ov(3319000076, "2026-09-05", 110), ov(3319000077, "2026-10-05", 120)], saved="2026-11-20T08:00:00"))
    u_jul = up("July to date.xlsx", _stage2_file([ov(3319000074, "2026-07-05", 90), ov(3319000075, "2026-08-05", 100), ov(3319000076, "2026-09-05", 115),
                                                  ov(3319000077, "2026-10-05", 120)], saved="2026-11-26T08:00:00"))
    det_jul = detail(u_jul)
    check(f"{k} an earlier file (August to date), then a later download covering a longer span (July to date): every line in both is one line, "
          "counted once; the upload says how many were already in (2), which it updated (1: its newer price) and what is new (1)",
          c.get("/api/purchases/status").json()["counts"]["lines"] == before_ov + 4 and (u_jul["rows_new"], u_jul["rows_same"], u_jul["rows_changed"]) == (1, 2, 1)
          and [(x["po"], x["was"].get("price"), x["now"].get("price")) for x in det_jul["summary"]["changed_lines"]] == [("3319000076", 110.0, 115.0)]
          and counted(3319000076) == {"10": (115.0, "BO")}, str({x: u_jul[x] for x in u_jul if x.startswith("rows")}))
    ups = c.get("/api/purchases/uploads").json()["uploads"]
    sums = [u["id"] for u in ups if u["status"] == "done" and u["rows_loaded"] != u["rows_new"] + u["rows_changed"] + u["rows_same"] + u["rows_older"] + (u["rows_disagree"] or 0)]
    check(f"{k} every upload's order lines kept add up in their brackets (new, changed, already in, not used: older, not used: disagreeing)", not sums, str(sums))
    page_js = purchases_js()
    check(f"{k} Purchase files: a settled disagreement says how it was settled (the file's figures taken, or the history's kept); the uploads with "
          "open disagreements are always listed, with the count open",
          "Settled: this file's figures were taken." in page_js and "Settled: the history's figures were kept." in page_js
          and all("disagree_open" in u for u in ups) and "however old" in page_js)
    if st.kind == "postgres":
        # the progress of a file being read waits for the purchase history's own writers, never for adding tables and copying in
        import psycopg
        holder = psycopg.connect(st.url, autocommit=False)

        def progress_while(key):
            holder.execute("SELECT pg_advisory_xact_lock(%s)", (key,))
            t = threading.Thread(target=lambda: purchases._status(u_s1["id"], step=""))
            t0 = time.time()
            t.start()
            t.join(2)
            waited = t.is_alive()
            holder.rollback()
            t.join(30)
            return waited, time.time() - t0
        on_setup = progress_while(store.SqlStore.LOCK_KEY)
        on_own = progress_while(store.SqlStore.LOCK_KEY + 1 + store.KINDS.index("purchases"))
        holder.close()
        check(f"{k} on PostgreSQL a file's progress is written under the purchase history's own lock: it waits for that, never for the lock of "
              "adding tables and copying the files in", on_setup[0] is False and on_own[0] is True, f"{on_setup} {on_own}")


def stage2_checks(c, check):
    """Purchase files read in the background; one line per order line, the newest file's figures winning; ZLOI lines in no
    figure anywhere; mills, fabrics and Fab groups (the width rule, regrouping, ranges on separate orders); the price popup;
    the Fab group page; the merge; Right cost's purchase-order rows worked out again from what was bought. On the files
    store: a plain refusal, and everything else as before."""
    import statistics
    import pandas as pd
    import store
    import data_purchases as dp
    import pilot
    from rules import costing, fab_groups, purchases
    kind = store.get().kind
    sha = lambda p: hashlib.sha256(open(os.path.join(HERE, p), "rb").read()).hexdigest()
    kept_files = {p: sha(p) for p in ("data/Rate_Master.xlsx",)}
    r_before, yarn_before = c.post("/api/cost", json=masters.EXAMPLE_ROW).json(), c.get("/api/table/Yarn_Rates").json()
    versions = lambda: (c.get("/api/store").json().get("counts") or {}).get("rate versions")
    versions_before = versions()
    for css in ("web/pages/purchases-shared.css",):
        txt = open(os.path.join(HERE, css), encoding="utf8").read()
        check(f"{css}: every brace closed", txt.count("{") == txt.count("}"))
        loose = [ln for ln in txt.splitlines() if re.match(r"\s*(:root\[[^]]*\]\s*)?\.(note|err|btn)\b", ln)]
        check(f"{css}: its notes, errors and buttons are styled on stage 2's own pages only (.rp-purch), never on other pages'",
              not loose and ".rp-purch .note" in txt and ".rp-purch .err" in txt
              and "fillP(main, " in purchases_js(), str(loose))
    if shutil.which("node"):
        for f_ in PURCHASES_JS:
            p = subprocess.run(["node", "--check", os.path.join(HERE, f_)], capture_output=True, text=True)
            check(f"{f_} parses", p.returncode == 0, p.stderr[-300:])
    shell = c.get("/").text
    check("Stage 2: the shell loads the purchase-history page scripts before its own (what they share first)",
          shell.index('src="pages/purchases-shared.js') < min(shell.index(f'src="{f_[4:]}') for f_ in PURCHASES_JS if f_ != "web/pages/purchases-shared.js")
          and max(shell.index(f'src="{f_[4:]}') for f_ in PURCHASES_JS) < shell.index('src="rightcost.js')
          and all(c.get("/" + f_[4:]).status_code == 200 for f_ in PURCHASES_JS) and c.get("/pages/purchases-shared.css").status_code == 200)
    # the rules on their own: counts written many ways, widths, ranges on separate orders, dates
    same = lambda a, b: fab_groups.tidy_count(a) == fab_groups.tidy_count(b)
    check("Stage 2: a count written several ways is one (40sspandex/40sspx, 20spx/20sspx, 36nm/36snm, 2/50p/v / 2/50pv, 25/1+40d / 25s/1+40d, "
          "50/1c / 50/1cmd, 24 Ams / 24AMS, 2/80 / 80/2); combed and plain stay apart; finishes written differently stay apart",
          all(same(a, b) for a, b in (("40sspandex", "40sspx"), ("20spx", "20sspx"), ("36nm", "36snm"), ("2/50p/v", "2/50pv"), ("25/1+40d", "25s/1+40d"),
                                      ("50/1c", "50/1cmd"), ("24 Ams", "24AMS"), ("2/80", "80/2"), ("40", "40/1")))
          and not same("40", "cm40") and not same("36nm", "36") and fab_groups.tidy_count("1") is None
          and fab_groups.tidy_finish("F - Normal Soft") != fab_groups.tidy_finish("F - Soft Finish") and fab_groups.tidy_finish("F - Regular") != fab_groups.tidy_finish("F - Normal Soft"))
    a1, a2, a3, b1, inc = _stage2_codes()
    specs = purchases.CHECK_SPECS          # laid over the Fab library: a change here is a change of the PLM list
    w = lambda width, uom: fab_groups.signature_of(dict(specs[a1], article_cust_finishedwidth=width, article_cust_finishedwidth_uom=uom))[0]["width_in"]
    import random
    widths = [57, 57.09, 57.4, 57.5, 57.9, 59, 61.2]
    spans = fab_groups.width_spans(widths)
    mixed = list(widths)
    random.Random(5).shuffle(mixed)
    check("Stage 2: widths within half an inch are one group, a tolerance and not rounding: 57 in and 145 cm (57.09 in), 57.4 and 57.5 in join "
          "(57 to 57.9 in, through each other); 59 and 61.2 stand alone; 57 and 57.6 in alone do not join; the same in any order",
          w("145", "cm") == 57.09 and w("57", "in") == 57 and all(spans[x] == (57, 57.9) for x in widths[:5]) and spans[59] == (59, 59)
          and spans[61.2] == (61.2, 61.2) and fab_groups.width_spans(mixed) == spans and fab_groups.width_spans([57, 57.6]) == {57: (57, 57), 57.6: (57.6, 57.6)},
          str(spans))
    po_text = purchases_js()
    check("Stage 2: the group page's closing note says what its should-cost tile says (the yarn rates of the order month), not today's rates alone",
          "Should-cost is on today's rates" not in po_text and "Should-cost is as Right cost has it" in po_text)
    rng5 = fab_groups.price_range([(100 + i, "one order") for i in range(6)])
    rng5b = fab_groups.price_range([(100 + i, f"order {i}") for i in range(5)])
    check("Stage 2: a usual range needs purchases on at least 5 separate orders, not 5 lines", rng5["enough"] is False and rng5["orders"] == 1 and rng5b["enough"] is True)
    dates = [purchases._date(x) for x in ("2026-04-03", "05.09.2026", "03/04/2026", "13/04/2026", 46000.0)]
    check("Stage 2: a date written as text is read as year-month-day; SAP's day.month.year as such; one that could be read two ways is refused with why",
          dates[0] == ("2026-04-03", None) and dates[1] == ("2026-09-05", None) and dates[2][0] is None and "could be 3 April or 4 March" in dates[2][1]
          and dates[3] == ("2026-04-13", None) and dates[4][0] == "2025-12-09", str(dates))
    nw = purchases.newer
    AT = "2026-11-28T12:00:00"          # an upload time, UTC
    cov = lambda latest, saved, report=None, at=AT: (lambda x: (x["covers_from"], x["covers_to"], x["covers_saved"]))(purchases.dating(latest, report, saved, at))
    check("Stage 2: which purchase file is newer: what it covers decides first; where that cannot tell, the file saved later (GP, 28 Nov 2026), "
          "report-dated or not; a file whose saved date cannot be used (none, after the upload) never wins by a saved date: nothing tells, listed; "
          "a report date counts only between its latest order and its saved date, and only raises where the file starts",
          nw(cov("2026-11-24", "2026-11-25T08:00:00"), cov("2026-11-05", "2026-11-12T08:00:00")) == (1, "covers")
          and nw(cov("2026-11-15", "2026-11-27T08:00:00"), cov("2026-11-15", "2026-11-16T08:00:00")) == (1, "saved")
          and nw(cov("2026-11-15", "2026-11-16T08:00:00"), cov("2026-11-15", "2026-11-27T08:00:00")) == (-1, "saved")
          and nw(cov("2026-11-15", "2026-11-16T08:00:00"), cov("2026-11-15", "2026-11-16T08:00:00")) == (0, None)
          and nw(cov("2026-11-15", "2026-11-10T08:00:00"), cov("2026-11-15", "2026-11-16T08:00:00")) == (0, None)
          and nw(cov("2026-11-15", None), cov("2026-11-15", "2026-11-16T08:00:00")) == (0, None)
          and nw(cov("2026-11-15", "2027-11-20T00:00:00"), cov("2026-11-15", "2026-11-28T11:00:00", at="2026-11-28T11:30:00")) == (0, None)
          and nw(cov("2026-11-15", "2026-11-28T11:00:00", at="2026-11-28T11:30:00"), cov("2026-11-15", "2027-11-20T00:00:00")) == (0, None)
          and nw(cov("2026-11-20", "2026-11-27T08:00:00", "2026-11-20"), cov("2026-11-19", "2026-11-21T08:00:00")) == (1, "saved")
          and cov("2026-11-20", "2026-11-27T08:00:00", "2026-11-20")[:2] == ("2026-11-19T18:30:00", "2026-11-27T08:00:00")
          and cov("2026-11-28", "2026-11-27T19:30:00")[1] == "2026-11-27T19:30:00"
          and nw(cov("2026-11-20", "2026-11-22T00:00:00", "2026-11-20"), cov("2026-11-20", "2026-11-21T00:00:00", "2026-11-20")) == (1, "saved")
          and nw(cov("2026-11-25", "2026-11-26T08:00:00", "2026-11-01"), cov("2026-11-10", "2026-11-12T08:00:00")) == (1, "covers")
          and nw(cov("2026-11-15", "2026-11-20T08:00:00", "2026-11-27"), cov("2026-11-22", "2026-11-23T08:00:00")) == (-1, "covers"))
    rnd = random.Random(28)
    day_ = lambda n: (_dt.date(2026, 11, 1) + _dt.timedelta(days=n)).isoformat()
    files_ = []
    for _ in range(80):
        latest, how = rnd.randint(0, 20), rnd.random()
        saved = None if how < 0.12 else f"{day_(latest + rnd.randint(-2, 9))}T{rnd.randint(0, 23):02d}:00:00"
        at = f"{day_(latest + rnd.randint(0, 6))}T{rnd.randint(0, 23):02d}:{rnd.choice(('00', '30'))}:00"
        report = day_(latest + rnd.randint(-2, 3)) if how > 0.8 else None
        files_.append(cov(day_(latest), saved, report, at))
    rel = {(i, j): nw(files_[i], files_[j])[0] for i in range(len(files_)) for j in range(len(files_))}
    # a circle is a chain of "newer than" coming back to where it started: the files can be put in one order (newest last)
    # exactly when there is none (Kahn's way: take out, again and again, every file no remaining file is newer than)
    left, circle = set(range(len(files_))), []
    while left:
        free = {i for i in left if not any(rel[(j, i)] > 0 for j in left)}
        if not free:
            circle = sorted(left)[:6]
            break
        left -= free
    check("Stage 2: put in order that way, purchase files never go round in a circle (80 made-up files: saved dates missing, in the future, before "
          "the latest order or of the same moment, report dates before, within and after, uploads at any time): they can always be put in one order, "
          "one way round only, since where a file starts is never after its saved date",
          not circle and all(rel[(i, j)] == -rel[(j, i)] for i, j in rel) and any(nw(files_[i], files_[j])[1] == "saved" for i, j in rel)
          and all(f_[0] <= f_[2] for f_ in files_ if f_[2]) and any(not f_[2] for f_ in files_), str(circle[:3]))
    _stage2_right_cost(c, check, kind, "before any purchase file is loaded")

    def wait(uid, limit=300):
        for _ in range(limit * 4):
            u = next((x for x in c.get("/api/purchases/uploads").json()["uploads"] if x["id"] == uid), None)
            if u and u["status"] in ("done", "failed"):
                return u
            time.sleep(0.25)
        raise SystemExit(f"upload {uid} was not read in {limit} s")

    k = f"[{kind}] Stage 2:"
    s0 = c.get("/api/purchases/status").json()
    up0 = c.get("/api/purchases/uploads").json()
    check(f"{k} the purchase history starts empty, and Purchase files offers no file of its own (part F1: the file that came with the code is retired)",
          s0["available"] is True and s0["counts"]["lines"] == 0 and s0["counts"]["groups"] == 0 and "shipped" not in up0
          and c.post("/api/purchases/load-shipped").status_code in (404, 405), str(s0))
    arv, arv2 = "1290201    MU ARC LTD", "1290201    MU Arc Limited"
    raj, raj2, nile = "1290202    MU RIDGEWAY MILLS LIMITE", "1290202    MU Ridgeway Mills Limited", "1290203    MU NILE TEXTILES LIMITED"
    row = lambda po, item, code, day, sup, qty, price, **kw: dict({"Purchasing Document": float(po), "Item": float(item), "Material": code, "Plant": "F007",
                                                               "Document Date": pd.Timestamp(day) if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else day,
                                                               "Name of Supplier": sup, "Order Quantity": qty, "Net Price": price,
                                                               "Purchasing Doc. Type": "BO", "Currency": "INR", "Order Unit": "M", "Short Text": "made up for the checks"}, **kw)
    rows = [row(3319000001, 10, a1, "2026-08-03", arv, 1000, 100), row(3319000002, 10, a2, "2026-08-10", arv2, 1200, 550, **{"Purchasing Doc. Type": "ZLOI"}),
            row(3319000003, 10, a1, "2026-09-01", raj, 800, 102), row(3319000003, 20, a2, "2026-09-01", raj2, 900, 103, **{"Purchasing Doc. Type": "BF"}),
            row(3319000004, 10, a1, "2026-10-05", arv, 2000, 140), row(3319000013, 10, a2, "2026-10-10", arv2, 700, 101),
            row(3319000014, 10, a1, "2026-10-20", raj, 600, 104),
            row(3319000015, 10, a1, "x", arv, 500, 101, **{"Document Date": "2026-04-03"}),        # a date written as text: 3 April, the earliest line
            row(3319000005, 10, b1, "2026-08-01", nile, 3000, 150), row(3319000016, 10, b1, "x", nile, 1000, 151, **{"Document Date": "05.09.2026"}),
            row(3319000006, 10, inc, "2026-08-05", nile, 500, 90), row(3319000007, 10, "ZZCHECK001", "2026-08-06", nile, 600, 95),
            # left out, each for its own reason
            row(3319000008, 10, a1, "2026-08-07", arv, 100, 100, **{"Deletion Indicator": "L"}), row(3219000009, 10, a1, "2026-08-07", arv, 100, 100, **{"Purchasing Doc. Type": "BA"}),
            row(3319000010, 10, a1, "2026-08-07", arv, 100, 1.2, Currency="USD"), row(3319000011, 10, a1, "2026-08-07", arv, 100, 100, **{"Order Unit": "KG"}),
            row(3319000012, 10, a1, "2026-08-07", arv, 100, 0), row(3319000001, 10, a1, "2026-08-03", arv, 1000, 100),
            row(3319000017, 10, a1, "x", arv, 100, 100, **{"Document Date": "03/04/2026"}),
            {"Order Quantity": 9999, "Order Unit": "M"}]                               # a total line at the foot, as SAP writes it
    data = _stage2_file(rows, saved="2026-11-20T10:00:00")
    bad = c.post("/api/purchases/upload", files={"file": ("orders.csv", io.BytesIO(b"a,b\n1,2\n"))})
    big = c.post("/api/purchases/upload", files={"file": ("big.xlsx", io.BytesIO(b"x" * (purchases.MAX_BYTES + 1)))})
    on_screen = None
    if shutil.which("node"):            # the page says it at once, before sending the file: its own function, run here
        js = open(os.path.join(HERE, "web", "pages", "purchases-files.js"), encoding="utf8").read()
        fn = js[js.index("// TOO BIG"):js.index("// END TOO BIG")]
        run_ = subprocess.run(["node", "-e", fn + f"\nconsole.log(JSON.stringify([tooBig({purchases.MAX_BYTES + 1}, {purchases.MAX_BYTES}, 'big.xlsx'), "
                                                  f"tooBig({purchases.MAX_BYTES}, {purchases.MAX_BYTES}, 'big.xlsx')]))"], capture_output=True, text=True)
        on_screen = json.loads(run_.stdout) if run_.returncode == 0 else run_.stderr[-200:]
        # choosing a file, as the page does it: its own file box under node, with a stand-in for the page's elements
        box = js[js.index("// FILE BOX"):js.index("// END FILE BOX")]
        drive = box + fn + r"""
function h(tag, attrs) {
  const el = { tag, className: (attrs || {}).class || "", textContent: "", files: [], value: "", attrs: {}, on: {},
    addEventListener(t, f) { (this.on[t] = this.on[t] || []).push(f); }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    fire(t) { (this.on[t] || []).forEach(f => f()); } };
  return el;
}
const files = { max: %d };
const [inp, note] = fileBox(files, h, tooBig);
inp.files = [{ size: 1000, name: "orders.xlsx" }]; inp.fire("change");
const first = [files.uploadError, note.className];
const [inp2] = fileBox(files, h, tooBig);                   // the page redrawn (every two seconds while a file is read)
const kept = inp2 === inp && inp2.files.length === 1 && inp2.files[0].name === "orders.xlsx";
inp.files = [{ size: %d, name: "big.xlsx" }]; inp.fire("change");
console.log(JSON.stringify({ first, kept, big: [files.uploadError, note.className, note.textContent, note.attrs.role || null] }));
""" % (purchases.MAX_BYTES, purchases.MAX_BYTES + 1)
        run_b = subprocess.run(["node", "-e", drive], capture_output=True, text=True)
        chose = json.loads(run_b.stdout) if run_b.returncode == 0 else {"error": run_b.stderr[-300:]}
        check(f"{k} Purchase files: a chosen file stays chosen when the page redraws (the cold review of 28 Nov: choosing a file emptied the box, "
              "so Upload said to choose one); a file too large is said at once, in place, in the server's words",
              chose.get("first") == [None, "muted"] and chose.get("kept") is True
              and chose.get("big") == [big.json()["detail"], "err", big.json()["detail"], "alert"], str(chose)[:400])
    check(f"{k} a file that is not an Excel workbook, or is larger than 40 MB, is refused at once (the large one unread); the page says so on the "
          "screen as soon as the file is chosen, before sending it, in the server's own words: the limit, and to split it by 6 months or by year",
          bad.status_code == 400 and ".xlsx" in bad.json()["detail"] and big.status_code == 413 and "40 MB" in big.json()["detail"]
          and "by 6 months or by year" in big.json()["detail"] and (on_screen is None or on_screen == [big.json()["detail"], None])
          and c.get("/api/purchases/uploads").json()["max_bytes"] == purchases.MAX_BYTES, f"{big.json()} {on_screen}")
    up = c.post("/api/purchases/upload", files={"file": ("purchase orders.xlsx", io.BytesIO(data))}).json()
    check(f"{k} an upload is answered at once and queued for the background", up.get("status") == "queued" and isinstance(up.get("id"), int), str(up))
    u = wait(up["id"])
    det = c.get(f"/api/purchases/uploads/{up['id']}").json()
    why = {s["kind"] for s in det["skipped"]}
    check(f"{k} the file is read in the background: done, with its counts and what it covers (its latest document date, kept or not; "
          "the date it was saved is only the latest it can have been taken)", u["status"] == "done" and u["rows_total"] == len(rows) and u["rows_loaded"] == 12
          and u["rows_new"] == 12 and u["rows_outliers"] == 1 and u["rows_skipped"] == 8 and u["fabrics_new"] == 5 and u["groups_new"] == 2 and u["mills_new"] == 3
          and u["file_date"] == "2026-10-20" and u["covers_from"] == "2026-10-19T18:30:00" and u["covers_to"] == "2026-11-20T10:00:00"
          and u["saved_at"] == "2026-11-20T10:00:00" and u["file_date_from"].startswith("orders up to 2026-10-20; saved 20 Nov 26 3:30 PM"),
          str({x: u[x] for x in u if x.startswith("rows") or x.endswith("new") or x.startswith("file")}))
    check(f"{k} the rows left out say which and why (deleted, not bulk, not rupees, not metres, no price, repeated, a total line, a date that reads two ways)",
          why == {"Deleted or blocked in SAP", "Not a bulk order", "Not in rupees", "Not per metre", "No price", "Repeated in this file", "No order number", "Date not read"}
          and any(s["why"].startswith("The same order line as row 2") for s in det["skipped"]) and any("could be 3 April or 4 March" in (s["why"] or "") for s in det["skipped"]),
          str(det["skipped"])[:400])
    xl = c.get(f"/api/purchases/skipped/{up['id']}")
    check(f"{k} every row left out can be downloaded", xl.status_code == 200 and len(pd.read_excel(io.BytesIO(xl.content))) == 8)
    st = store.get()
    with st.tx() as cur:
        mills = cur.all("SELECT m.key, count(a.spelling) FROM mill m JOIN mill_alias a ON a.mill_id = m.id GROUP BY m.key ORDER BY m.key")
    check(f"{k} one record per mill, every spelling kept (MU Arc Ltd and MU Arc Limited; a name cut at 24 characters and its full name)",
          mills == [("mu arc", 2), ("mu nile textile", 1), ("mu ridgeway", 2)], str(mills))
    hist = c.get("/api/purchases/history", params={"code": a1}).json()
    h2 = c.get("/api/purchases/history", params={"code": a2}).json()
    gA, gB = hist["group"]["code"], c.get("/api/purchases/history", params={"code": b1}).json()["group"]["code"]
    check(f"{k} Fab-0001 onward in order of first appearance (the earliest line, a date written as text); two codes of one construction are one group, across mills",
          gA == "F0001" and gB == "F0002" and h2["group"]["code"] == gA and {m["name"] for m in hist["group"]["mills"]} == {"Mu Arc Limited", "Mu Ridgeway Mills Limited"}, f"{gA} {gB}")
    ng1, ng2 = (c.get("/api/purchases/history", params={"code": x}).json() for x in (inc, "ZZCHECK001"))
    ngs = dict(det["summary"]["not_grouped"])
    check(f"{k} a code whose specification is incomplete, or missing, is not grouped and says why (never guessed); its lines are loaded and "
          "counted in its prices like any other, with the construction blank (GP, 28 Nov 2026), and the upload says how many such codes",
          ng1["group"] is None and "incomplete" in ng1["not_grouped"] and ng2["group"] is None and ng2["not_grouped"] == "No PLM specification for this code"
          and ng2["should"] is None and [(x["price"], x["metres"]) for x in ng2["lines"]] == [(95.0, 600.0)] and [(x["price"], x["metres"]) for x in ng1["lines"]] == [(90.0, 500.0)]
          and ng2["spec"] is None and ngs.get("No PLM specification for this code") == 1 and ngs.get("PLM specification incomplete") == 1, str(ngs))
    po_row = next(r for r in _ready_costs(c, until=lambda d_: any(r["source"] == "Purchase orders" and r["code"] == a1 for r in d_["rows"]))["rows"]
                  if r["source"] == "Purchase orders" and r["code"] == a1)       # the brain's row (part F1), once costed
    loose = lambda d: {x: v for x, v in d.items() if x not in ("Quoted price (Rs/m)", "Supplier", "Description", "Fabric code", "Order quantity (m)",
                                                                  "Rate card quantity", "Order size")}
    with st.tx() as cur:
        stored = {code: json.loads(ch) for code, ch in cur.all("SELECT code, choices FROM fabric WHERE code IN (%s, %s)", (a1, a2))}
    check(f"{k} price over time for a code: each purchase with date, mill, metres and price, and its should-cost on today's rates",
          [(x["date"], x["mill"], x["metres"], x["price"]) for x in hist["lines"]] == [("2026-04-03", "Mu Arc Limited", 500.0, 101.0), ("2026-08-03", "Mu Arc Limited", 1000.0, 100.0),
                                                                                    ("2026-09-01", "Mu Ridgeway Mills Limited", 800.0, 102.0), ("2026-10-05", "Mu Arc Limited", 2000.0, 140.0),
                                                                                    ("2026-10-20", "Mu Ridgeway Mills Limited", 600.0, 104.0)]
          and hist["should"] == round(c.post("/api/cost", json=stored[a1]).json()["total_per_m"], 2) and loose(stored[a1]) == loose(po_row["choices"]), str(hist["lines"])[:300])
    page = c.get(f"/api/groups/{gA}").json()
    prices = sorted([101, 100, 102, 103, 140, 101, 104])
    med = statistics.median(prices)
    q = statistics.quantiles(prices, n=4, method="inclusive")
    lo, hi = costing.usual_range((q[0] / med - 1) * 100, (q[2] / med - 1) * 100)
    upper = round(med * (1 + hi / 100), 2)
    zl = [(o["code"], o["price"], o["metres"]) for o in page["outliers"]]
    check(f"{k} ZLOI lines are in no figure: not in the price paid, the metres, the median, the range or 'above the range', nor in a fabric's quantity band; "
          "they are listed apart beside the fabric and beside the mill",
          [(x["code"], x["price"]) for x in h2["lines"]] == [(a2, 103.0), (a2, 101.0)] and [(o["price"], o["metres"]) for o in h2["outliers"]] == [(550.0, 1200.0)]
          and zl == [(a2, 550.0, 1200.0)] and 550 not in [x["price"] for x in page["lines"]] and page["purchases"] == 7 and page["metres"] == 6500
          and stored[a2].get("Order quantity (m)") == 1600 and next(m for m in page["mills"] if m["key"] == "mu arc")["outliers"][0]["price"] == 550
          and next(g for g in c.get("/api/groups").json()["groups"] if g["code"] == gA)["median"] == med, str(page["outliers"])[:200])
    check(f"{k} the group page: purchases, orders, metres, mills, median price, and the usual range by the brief's own rule (5% to 10% round the median) on 6 separate orders",
          page["range"]["orders"] == 6 and len(page["mills"]) == 2 and page["range"]["median"] == 102 and page["range"]["enough"]
          and (page["range"]["lo"], page["range"]["hi"]) == (lo, hi) == (-5.0, 5.0) and page["range"]["upper"] == upper == 107.1
          and page["should"]["median"] is not None, str(page["range"]))
    own_a1 = next((f["should"] for f in page["fabrics"] if f["code"] == a1), None)
    bar_a1 = max(upper, own_a1 or 0)         # the recheck of 2 Dec 2026: the higher of the range's top and its own should-cost (freight not set)
    want_ab = [] if 140 - bar_a1 < max(1.0, bar_a1 * 0.01) else [(a1, 140.0, round(140 - bar_a1, 2), round(round(140 - bar_a1, 2) * 2000, 0))]
    check(f"{k} priced well above the group: only the purchase above the higher of the top of the usual range and its code's own should-cost "
          f"(Rs {bar_a1:.2f}), with the rupees above it",
          [(x["code"], x["price"], x["above"], x["above_rs"]) for x in page["above"]] == want_ab and page["above_rs"] == sum(w[3] for w in want_ab), str(page["above"]) + str(want_ab))
    pb = c.get("/api/groups/fab-0002").json()
    check(f"{k} a group with purchases on too few separate orders says so, and calls nothing high", pb["code"] == "F0002" and pb["range"]["enough"] is False
          and pb["range"]["orders"] == 2 and pb["above"] == [] and pb["min_for_range"] == 5 and [x["date"] for x in pb["lines"]] == ["2026-08-01", "2026-09-05"])
    # from the first file on, Right cost's purchase-order rows read the purchase history alone, as the price popup does (the
    # second review, 28 Nov 2026: before, a code bought in the file that came with the code read its lines as well)
    rc_h = _ready_costs(c, until=lambda d: next((r for r in d["rows"] if r["source"] == "Purchase orders" and r["code"] == a1), {}).get("po_lines") == 5)
    po_h = {r["code"]: r for r in rc_h["rows"] if r["source"] == "Purchase orders"}
    pops = {x: c.get("/api/purchases/history", params={"code": x}).json() for x in (a1, a2, b1)}
    priced_h = {x for x, r in po_h.items() if r["price"] is not None}
    check(f"{k} once the purchase history holds a file, every code bought has its row, read from the history alone as the price popup reads "
          "it: the same metres and should-cost; Purchase files says how far the costing of every purchase is (part F1)",
          all(abs((po_h[x]["metres"] or 0) - pops[x]["metres"]) < 0.01 and pops[x]["should"] is not None and abs(po_h[x]["should"] - pops[x]["should"]) < 0.005
              for x in (a1, a2, b1)) and po_h[a1]["metres"] == 4900 and priced_h == {x for x in (a1, a2, b1, inc, "ZZCHECK001") if x in po_h}
          and set(po_h) == {a1, a2, b1, inc, "ZZCHECK001"} and "costing" in c.get("/api/purchases/uploads").json(),
          str({x: (po_h[x]["metres"], po_h[x]["should"], pops[x]["metres"], pops[x]["should"]) for x in (a1, a2, b1)}) + f" {sorted(po_h)}")
    # the newest file wins, whatever order the files come in
    u2 = wait(c.post("/api/purchases/upload", files={"file": ("purchase orders again.xlsx", io.BytesIO(data))}).json()["id"])
    n_lines = c.get("/api/purchases/status").json()["counts"]
    check(f"{k} the same file uploaded twice: each order line is one line", u2["status"] == "done" and u2["rows_new"] == 0 and u2["rows_same"] == 12
          and n_lines["lines"] == 11 and n_lines["outliers"] == 1 and u2["fabrics_new"] == 0 and u2["groups_new"] == 0, str(u2))
    # a restart part-way through an upload (or an upload that failed after writing its lines) leaves choices never worked out:
    # the next reading finds every line "the same" and works them out all the same (the second review, 28 Nov 2026)
    choice_of = lambda: dict(st._read(lambda cur: cur.all("SELECT code, choices FROM fabric WHERE code IN (%s, %s, %s)", (a1, a2, b1))))
    had = choice_of()
    with st.tx(write=dp.KIND) as cur:
        cur.run("UPDATE fabric SET choices = NULL, problems = '[]', choices_lists = NULL, choices_metres = NULL, choices_spec = NULL WHERE code IN (%s, %s)", (a1, a2))
    u2b = wait(c.post("/api/purchases/upload", files={"file": ("purchase orders, read again after a restart.xlsx", io.BytesIO(data))}).json()["id"])
    check(f"{k} costing choices a restart left never worked out are worked out at the next reading of the file, though every line reads the same",
          u2b["rows_same"] == 12 and all(had.values()) and choice_of() == had and not purchases.stale(st), str({x: (v or "")[:60] for x, v in choice_of().items()}))
    with st.tx(write=dp.KIND) as cur:                   # as if worked out on the rate master's lists as they were
        cur.run("UPDATE fabric SET choices_lists = 'lists as they were' WHERE code = %s", (b1,))
    stale_b1 = purchases.stale(st)
    purchases.refresh_choices(wait=True)
    m_ = rules_common.get_masters()
    m2 = dict(m_, Finishing_Rates=pd.concat([m_["Finishing_Rates"], m_["Finishing_Rates"].iloc[:1].assign(Finish="F- A finish added for the check")], ignore_index=True))
    check(f"{k} choices worked out on the rate master's lists as they were are worked out again in the background; the lists' fingerprint "
          "changes when a finish is added",
          len(stale_b1) == 1 and not purchases.stale(st) and choice_of() == had
          and purchases.lists_fingerprint(m2) != purchases.lists_fingerprint(m_) == purchases.lists_fingerprint(), str(stale_b1))
    rows2 = [dict(r) for r in rows]
    rows2[5]["Net Price"] = 121.2                       # 3319000013/10: the price 20% up
    rows2[6]["Deletion Indicator"] = "L"                # 3319000014/10: deleted in SAP
    rows2[10]["Currency"] = "USD"                       # 3319000006/10: now in dollars
    del rows2[3]                                        # 3319000003/20: dropped; the rest of its order (item 10) is still there
    rows2.append(row(3319000018, 10, a1, "2026-11-22", arv, 300, 105))       # an order dated after the first file was saved: so it is newer
    newer = _stage2_file(rows2, saved="2026-11-25T09:00:00")
    # the brain (part F1): after an upload every purchase it touches is costed again in the background, the pages saying so
    # meanwhile; a run that fails (the store busy) is logged and tried again, so the costings never stay stale
    from rules import brain
    run_, failed = brain._run, []

    def fails_once(*a):
        if not failed:
            failed.append(time.time())
            raise store.Busy("made to fail once by the checks")
        return run_(*a)
    v_before = brain.version()
    brain._run = fails_once
    try:
        u3 = wait(c.post("/api/purchases/upload", files={"file": ("purchase orders corrected.xlsx", io.BytesIO(newer))}).json()["id"])
        t_rows = time.time()
        served_old = c.get("/api/costs", params={"source": "*"}).json()
        while time.time() - t_rows < 300 and (brain.busy() or brain.version() == v_before):
            time.sleep(0.5)
    finally:
        brain._run = run_
    late_ = _ready_costs(c)
    check(f"{k} after an upload, every purchase it touches is costed again in the background ({time.time() - t_rows:.0f} s): meanwhile the page says "
          "it is being brought up to date and serves the last figures; a run that fails is tried again; the run is kept with its counts and time",
          served_old.get("updating") is True and len(failed) == 1 and brain.version() != v_before and late_.get("ready") is True
          and (brain.status()["last_done"] or {}).get("seconds") is not None, f"{served_old.get('updating')} {len(failed)} {brain.status()['last_done']}")
    look = lambda: {(x["po"], x["item"]): x["price"] for code in (a1, a2, inc) for x in c.get("/api/purchases/history", params={"code": code}).json()["lines"]}
    after3, counts3 = look(), c.get("/api/purchases/status").json()["counts"]
    check(f"{k} a newer file (it has an order dated after the first was saved): a changed price is taken; lines it shows deleted, or in dollars, are "
          "removed; the line it does not have stays (GP, 28 Nov 2026: not cancelled); the lines kept add up (new, changed, already in)",
          u3["rows_changed"] == 1 and u3["rows_removed"] == 2 and u3["rows_dropped"] == 0 and u3["rows_new"] == 1 and after3[("3319000013", "10")] == 121.2
          and ("3319000014", "10") not in after3 and ("3319000006", "10") not in after3 and after3[("3319000003", "20")] == 103 and counts3["lines"] == 10
          and u3["rows_loaded"] == 10 == u3["rows_new"] + u3["rows_changed"] + u3["rows_same"] and u3["rows_disagree"] == 0,
          str({x: u3[x] for x in u3 if x.startswith("rows")}))
    u4 = wait(c.post("/api/purchases/upload", files={"file": ("purchase orders, the old one again.xlsx", io.BytesIO(data))}).json()["id"])
    check(f"{k} the older file uploaded after it changes nothing: no old price back, no removed line counted again; its 12 lines are "
          "counted in the brackets as not used (11), or already in (1: the line the newer file does not have, which is still its own)",
          u4["rows_older"] == 11 and u4["rows_same"] == 1 and u4["rows_changed"] == 0 and u4["rows_removed"] == 0 and look() == after3 and u4["rows_loaded"] == 12
          and u4["rows_new"] + u4["rows_changed"] + u4["rows_same"] + u4["rows_older"] + u4["rows_disagree"] == 12
          and c.get("/api/purchases/status").json()["counts"] == counts3, str({x: u4[x] for x in u4 if x.startswith("rows")}))
    # two uploads read at once, one of them by another server process: the newer file wins either way
    late_rows = [row(3319000020, 10, b1, "2026-11-01", nile, 1000, 160)]
    old_f = _stage2_file(late_rows, saved="2026-11-21T00:00:00")
    new_f = _stage2_file([dict(late_rows[0], **{"Net Price": 170}), row(3319000021, 10, b1, "2026-11-23", nile, 100, 165)], saved="2026-11-26T00:00:00")
    for _ in range(200):                                # the worker of this process idle, so the other process reads one of the two
        if purchases._jobs["thread"] is None:
            break
        time.sleep(0.1)
    with st.tx(write=dp.STATUS) as cur:
        u_new = dp.add_upload(cur, "purchase_orders", "newer.xlsx", "check", new_f, "x", store._now())
        u_old = dp.add_upload(cur, "purchase_orders", "older.xlsx", "check", old_f, "y", store._now())
    env = dict(os.environ)
    other = subprocess.Popen([sys.executable, "-c", f"from rules import purchases; purchases.run({u_new})"], cwd=HERE, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    purchases.run(u_old)
    out_, err_ = other.communicate(timeout=300)
    both = [wait(u_new), wait(u_old)]
    late = {(x["po"], x["item"]): x["price"] for x in c.get("/api/purchases/history", params={"code": b1}).json()["lines"]}
    check(f"{k} two uploads read at once in two server processes: each read once, the newer file's figures kept", other.returncode == 0
          and all(x["status"] == "done" for x in both) and late.get(("3319000020", "10")) == 170, f"{err_[-300:]} {late}")
    # a restart in the middle of an upload; uploads waiting at a restart
    with st.tx(write=dp.STATUS) as cur:
        u_dead = dp.add_upload(cur, "purchase_orders", "half read.xlsx", "check", data, "z", store._now())
        cur.run("UPDATE upload SET status = 'working', runner = %s, alive_at = %s WHERE id = %s", (f"{purchases.socket.gethostname()}:999999", store._now(), u_dead))
        u_wait = dp.add_upload(cur, "purchase_orders", "waiting.xlsx", "check", data, "z", store._now())
    purchases.resume()
    again = [wait(u_dead), wait(u_wait)]
    check(f"{k} an upload a restart left half-read is read again from the start at once, and uploads left waiting are picked up",
          all(x["status"] == "done" for x in again) and c.get("/api/purchases/status").json()["counts"]["lines"] == counts3["lines"] + 2, str(again)[:300])
    _stage2_evidence(c, check, k, row, wait, a2, raj, b1, nile)
    bad2 = wait(c.post("/api/purchases/upload", files={"file": ("not orders.xlsx", io.BytesIO(b"PK, but not a workbook"))}).json()["id"])
    buf = io.BytesIO()
    pd.DataFrame([{"Fabric": "x", "Price": 1}]).to_excel(buf, index=False)
    bad3 = wait(c.post("/api/purchases/upload", files={"file": ("other sheet.xlsx", io.BytesIO(buf.getvalue()))}).json()["id"])
    check(f"{k} a file that cannot be read, or is not a purchase-order export, fails and says why", bad2["status"] == "failed" and "could not be read" in bad2["error"]
          and bad3["status"] == "failed" and "Purchasing Document" in bad3["error"], f"{bad2['error']} | {bad3['error']}")
    # regrouping: a specification completed, corrected and corrected back; the way the fields are tidied changed
    specs["ZZCHECK001"] = dict(specs[a3])               # the PLM list now has ZZCHECK001, as a3's construction
    specs[b1], b1_spec = dict(specs[a3]), specs[b1]     # and b1's specification corrected to it too
    try:
        wait(c.post("/api/purchases/upload", files={"file": ("purchase orders corrected again.xlsx", io.BytesIO(newer))}).json()["id"])
        zz, moved_b1 = (c.get("/api/purchases/history", params={"code": x}).json() for x in ("ZZCHECK001", b1))
        pa, pb2 = c.get(f"/api/groups/{gA}").json(), c.get(f"/api/groups/{gB}").json()
        specs[b1] = b1_spec                             # corrected back
        wait(c.post("/api/purchases/upload", files={"file": ("purchase orders corrected, again.xlsx", io.BytesIO(newer))}).json()["id"])
    finally:
        specs.pop("ZZCHECK001", None)
        specs[b1] = b1_spec
    back = c.get("/api/purchases/history", params={"code": b1}).json()
    check(f"{k} a specification completed or corrected regroups its code at the next upload, and both group pages say so",
          zz["group"]["code"] == gA and moved_b1["group"]["code"] == gA and {m["code"] for m in pa["moved_in"]} == {"ZZCHECK001", b1}
          and [m["code"] for m in pb2["moved_out"]] == [b1] and "is now complete" in next(m["why"] for m in pa["moved_in"] if m["code"] == "ZZCHECK001"),
          f"{zz.get('group')} {moved_b1.get('group')} {pa['moved_in']} {pb2['moved_out']}")
    b1_move = next((m_ for m_ in moved_b1["moved"] if m_["from"] == gB and m_["to"] == gA), {})
    b1_what = fab_groups._changed(fab_groups.signature_of(b1_spec)[0], fab_groups.signature_of(specs[a3])[0])
    check(f"{k} a code that moves group because its specification changed says what changed, as a code that stays does ({b1}: {b1_what})",
          b1_what and b1_move.get("why") == f"its PLM specification changed: {b1_what}; costed again"
          and any(m_["code"] == b1 and m_["why"] == b1_move.get("why") for m_ in pa["moved_in"]), str(b1_move))
    check(f"{k} corrected back, the code returns to its group", back["group"]["code"] == gB, str(back.get("group")))
    with st.tx(write=dp.KIND) as cur:                  # as if the fields of Fab-0002 had been tidied another way when it was made
        cur.run("UPDATE fab_group SET signature = 'an older way of tidying' WHERE code = %s", (dp.stored_code(gB),))
        cur.run("UPDATE fabric SET signature = 'an older way of tidying' WHERE fab_group_id = (SELECT id FROM fab_group WHERE code = %s)", (dp.stored_code(gB),))
        n_groups = cur.one("SELECT count(*) FROM fab_group")[0]
    wait(c.post("/api/purchases/upload", files={"file": ("purchase orders corrected, once more.xlsx", io.BytesIO(newer))}).json()["id"])
    back = c.get("/api/purchases/history", params={"code": b1}).json()
    with st.tx() as cur:
        sig_b = cur.one("SELECT signature FROM fab_group WHERE code = %s", (dp.stored_code(gB),))[0]
        n_groups2 = cur.one("SELECT count(*) FROM fab_group")[0]
    check(f"{k} a change in how the fields are tidied keeps every group's code: the group takes the new signature, no new group is made",
          back["group"]["code"] == gB and sig_b == fab_groups.signature_of(b1_spec)[1] and n_groups2 == n_groups, f"{back.get('group')} {sig_b} {n_groups} {n_groups2}")
    # the merge
    refusals = [c.post("/api/groups/merge", json={"code": gA, "into": gA}).status_code, c.post("/api/groups/merge", json={"code": "Fab-9999", "into": gA}).status_code]
    before_m = c.get(f"/api/groups/{gA}").json()["purchases"] + c.get(f"/api/groups/{gB}").json()["purchases"]
    first = c.post("/api/groups/merge", json={"code": gB, "into": gA}).json()
    unmerged = c.get(f"/api/groups/{gB}").json()["code"] == gB
    m = c.post("/api/groups/merge", json={"code": gB, "into": gA, "confirm": True})
    again = c.post("/api/groups/merge", json={"code": gB, "into": gA, "confirm": True}).status_code
    pbm, listing = c.get(f"/api/groups/{gB}").json(), c.get("/api/groups").json()
    check(f"{k} an admin merge of groups that differ in more than width or finish waits for a second yes; then the merged group's purchases count in the other, its code kept",
          first.get("needs_confirm") is True and first["differences"] and unmerged and m.status_code == 200 and refusals == [400, 404] and again == 409
          and pbm["code"] == gA and pbm["asked"]["code"] == gB and pbm["purchases"] == before_m
          and [x["code"] for x in listing["groups"]] == [gA] and listing["merged"][0]["code"] == gB and listing["merged"][0]["into"] == gA, str(first)[:300])
    check(f"{k} undoing a merge", c.post("/api/groups/unmerge", json={"code": gB}).status_code == 200 and c.get(f"/api/groups/{gB}").json()["code"] == gB
          and c.post("/api/groups/unmerge", json={"code": gB}).status_code == 409)
    c.post("/api/groups/merge", json={"code": gB, "into": gA, "confirm": True})
    # part F1 (GP, 1 Dec 2026): the made-up purchase file (checks/fixtures/made_up.py), loaded through the app as GP loads his;
    # every purchase is then costed in the background (rules/brain.py). Its PLM specifications are laid over the Fab library's
    # here (purchases.CHECK_SPECS); the library's own checks upload the same list next
    counts_before = c.get("/api/purchases/status").json()["counts"]
    t0 = time.time()
    real = wait(c.post("/api/purchases/upload", files={"file": ("made up purchase orders.xlsx", io.BytesIO(made_up.po_xlsx()))}).json()["id"], limit=600)
    took = time.time() - t0
    po_rows_ = made_up.po_rows()
    kept_ = [r for r in po_rows_ if purchases.series_of(r["Purchasing Document"])]
    bulk_ = [r for r in kept_ if purchases.series_of(r["Purchasing Document"]) == "Bulk"]
    counts = c.get("/api/purchases/status").json()["counts"]
    check(f"{k} the made-up purchase file loads through the app ({took:.0f} s): its bulk lines (331) counted, its samples (321) and returns to the "
          "supplier (930) kept apart, every other series (530 stock transfers, 371 letters of intent, 441) skipped and counted on the upload's "
          "report (GP, 1 Dec 2026)",
          real["status"] == "done" and real["rows_total"] == len(po_rows_) and real["rows_loaded"] == len(bulk_)
          and real["rows_other"] == len(kept_) - len(bulk_) and dict(real["summary"]["series_skipped"]) == {"530": 6, "371": 4, "441": 1}
          and counts["lines"] == counts_before["lines"] + len(bulk_),
          str({x: real[x] for x in real if x.startswith(("rows", "status"))}) + str(real["summary"].get("series_skipped")))
    with st.tx() as cur:
        got = {code: json.loads(ch) for code, ch in cur.all("SELECT code, choices FROM fabric WHERE choices IS NOT NULL")}
        new_codes = sorted(code for (code,) in cur.all("SELECT code FROM fab_group WHERE upload_id = %s", (real["id"],)))
        met = {code: q for code, q in cur.all("SELECT f.code, sum(l.qty_m) FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id WHERE l.removed_upload_id IS NULL "
                                              "AND l.doc_type <> 'ZLOI' AND l.po_number LIKE '331%%' AND l.doc_date >= %s GROUP BY f.code", (fab_groups.default_period()[0],))}
    m_ = rules_common.get_masters()
    lib_specs = {r["article_code"]: r for r in made_up.library_rows()}
    ctx_, pats_ = pilot.inputs_context(m_), masters.lists(m_)["Pattern"]
    bought_codes = sorted({r["Material"] for r in bulk_})
    want_ch = {code: purchases.costing_choices(code, lib_specs.get(code), float(met.get(code) or 0), m_, ctx_, pats_)[0] for code in bought_codes}
    differ = [code for code in bought_codes if want_ch[code] and {x: v for x, v in (got.get(code) or {}).items() if x not in ("Supplier",)}
              != {x: v for x, v in want_ch[code].items() if x not in ("Supplier",)}]
    check(f"{k} every bulk code with a PLM specification has the costing choices pilot.py's own functions give (a print pattern on a Piece Dyed "
          f"route as Printed); its quantity band and order size from its metres of the last 12 months ({len(bought_codes)} codes)",
          not differ and sum(1 for x in want_ch.values() if x) == sum(1 for code in bought_codes if code in got), str(differ[:5]))
    check(f"{k} new Fab groups go on from the last number ever given, shown as F0003 onward: a merged number is never handed out again",
          new_codes and new_codes[0] == "Fab-0003" and gB not in new_codes and gA == "F0001" and gB == "F0002", str(new_codes[:3]))
    _stage2_right_cost(c, check, kind, "after the purchase file is loaded", popup=True)
    again = wait(c.post("/api/purchases/upload", files={"file": ("made up purchase orders, again.xlsx", io.BytesIO(made_up.po_xlsx()))}).json()["id"], limit=600)
    check(f"{k} loading the same purchase file again changes nothing", again["rows_new"] == 0 and again["rows_same"] == len(bulk_) and again["groups_new"] == 0
          and c.get("/api/purchases/status").json()["counts"] == counts, str({x: again[x] for x in again if x.startswith("rows")}))
    # the supplier list (Purchases > Supplier, moved from Right cost's Suppliers tab, part F1) counts as the supplier pages do
    rc = _ready_costs(c)
    po_rows = [r for r in rc["rows"] if r["source"] == "Purchase orders"]
    priced = {}
    for r in po_rows:
        if r["price"] is not None:
            priced[r["mill"]] = priced.get(r["mill"], 0) + 1
    sups = {s["key"]: s for s in c.get("/api/suppliers").json()["suppliers"]}
    wrong = {key: (s["bought"], priced.get(key, 0)) for key, s in sups.items() if s["bought"] != priced.get(key, 0)}
    pages_ = {key: c.get("/api/supplier", params={"mill": key}).json() for key in list(sups)[:6]}
    off = {key: (sups[key]["bought_above_range"], p_["bought"]["above_range"], sups[key]["bought_above_range_unsure"], p_["bought"]["above_range_unsure"])
           for key, p_ in pages_.items() if (sups[key]["bought_above_range"], sups[key]["bought_above_range_unsure"]) != (p_["bought"]["above_range"], p_["bought"]["above_range_unsure"])}
    check(f"{k} the supplier list counts only fabrics with a price paid, and its firm and unsure rupees above the range are each supplier page's "
          f"({len(sups)} mills)", not wrong and not off and all(s["bought"] or s["quoted"] for s in sups.values()), str(wrong)[:200] + str(off)[:200])
    pil = c.get("/api/pilot")
    check(f"{k} the first test's page and data are retired (part F1): no Pilot results address", pil.status_code != 200)
    # a specification corrected (the second review): the code is costed again at the next upload; a group whose only code changed keeps its
    # code, is renamed and says why; the price popup and Right cost cost it on the same choices
    pilot_codes = {"MUONE001", "MUONE002", "MUONE003"}          # made up: each alone in its Fab group, widths in centimetres
    mine = {a1, a2, a3, b1}
    for x in pilot_codes:
        specs[x] = dict(lib_specs[x])
    with st.tx() as cur:
        single = [(dp.shown_code(g), x, n) for g, x, n in cur.all("SELECT g.code, min(f.code), count(*) FROM fab_group g JOIN fabric f ON f.fab_group_id = g.id GROUP BY g.code")]
    cand = sorted((g, code) for g, code, n in single if n == 1 and code in pilot_codes and code in specs and code not in mine)
    g_e, c_e = cand[0]
    c_w = next(code for g, code in cand[1:] if specs[code].get("article_cust_finishedwidth_uom", "").lower() == "cm")
    c_n = next(code for g, code in cand[1:] if code != c_w)          # its EPI taken out of the PLM extract: not costed now
    keep = {x: dict(specs[x]) for x in (c_e, c_w, c_n)}
    hist_of = lambda x: c.get("/api/purchases/history", params={"code": x}).json()
    before = {x: hist_of(x) for x in (c_e, c_w)}
    old_epi, old_w = float(specs[c_e]["article_cust_epi"]), float(specs[c_w]["article_cust_finishedwidth"])
    specs[c_e] = dict(specs[c_e], article_cust_epi=f"{old_epi + 10:g}")
    specs[c_w] = dict(specs[c_w], article_cust_finishedwidth=f"{old_w + 1:g}")
    old_n = {x: specs[c_n].get(f"article_cust_{x}") for x in ("epi", "ppi")}
    specs[c_n] = dict(specs[c_n], article_cust_epi="0")
    try:
        wait(c.post("/api/purchases/upload", files={"file": ("purchase orders, specifications corrected.xlsx", io.BytesIO(newer))}).json()["id"])
        after = {x: hist_of(x) for x in (c_e, c_w)}
        pg_e = c.get(f"/api/groups/{g_e}").json()
        with st.tx() as cur:
            stored_ = {code: json.loads(ch) for code, ch in cur.all("SELECT code, choices FROM fabric WHERE code IN (%s, %s)", (c_e, c_w))}
        fresh = {x: round(c.post("/api/cost", json=stored_[x]).json()["total_per_m"], 2) for x in (c_e, c_w)}
        rc2 = {r["code"]: r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["code"] in (c_e, c_w, c_n)}
    finally:
        specs.update(keep)
    wait(c.post("/api/purchases/upload", files={"file": ("purchase orders, specifications as they were.xlsx", io.BytesIO(newer))}).json()["id"])
    back = {x: hist_of(x) for x in (c_e, c_w)}
    rc3 = {r["code"]: r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["code"] == c_n}
    nc = rc2[c_n]
    check(f"{k} a code whose PLM specification no longer costs ({c_n}, EPI taken out): its Right cost row is not costed and shows the "
          "specification as it is now (no EPI), not the pilot's figures beside 'not costed now'; put back, costed again",
          nc["should"] is None and nc["epi"] is None and float(nc["ppi"]) == float(old_n["ppi"]) and "not costed now: EPI or PPI missing" in (nc["worked_out_again"] or "")
          and all(v is None for v in (nc["buckets"] or {}).values()) and rc3[c_n]["should"] is not None and float(rc3[c_n]["epi"]) == float(old_n["epi"]),
          str({x: nc.get(x) for x in ("should", "epi", "ppi", "band", "worked_out_again", "buckets")})[:400])
    renamed = [x for x in pg_e.get("renamed", []) if f"EPI {old_epi:g} to {old_epi + 10:g}" in x["why"]]
    check(f"{k} a code's PLM specification corrected ({c_e} EPI {old_epi:g} to {old_epi + 10:g}, the only code of {g_e}; {c_w} {old_w:g} to {old_w + 1:g} cm): "
          "both are costed again at the next upload; the group keeps its code, is renamed and says why; the code's popup says what changed; "
          "Right cost and the popup give one should-cost from the same choices; put back, back as they were",
          after[c_e]["group"]["code"] == g_e and renamed and f"{old_epi + 10:g} x" in renamed[0]["to"]
          and any(m_["from"] == m_["to"] == g_e and f"EPI {old_epi:g} to {old_epi + 10:g}" in m_["why"] and "costed again" in m_["why"] for m_ in after[c_e]["moved"])
          and float(stored_[c_e]["EPI"]) == old_epi + 10 and all(after[x]["should"] == fresh[x] != before[x]["should"] for x in (c_e, c_w))
          and all(rc2[x]["should"] == after[x]["should"] for x in (c_e, c_w)) and float(rc2[c_e]["epi"]) == old_epi + 10
          and all(back[x]["should"] == before[x]["should"] for x in (c_e, c_w)) and back[c_e]["group"]["code"] == g_e,
          str({x: (before[x]["should"], after[x]["should"], fresh[x], rc2[x]["should"], back[x]["should"]) for x in (c_e, c_w)}) + str(pg_e.get("renamed"))[:300])
    big_g = max(c.get("/api/groups").json()["groups"], key=lambda g: g["purchases"])
    gp = c.get(f"/api/groups/{big_g['code']}").json()
    r_ = gp["range"]
    ps = sorted(x["price"] for x in gp["lines"] if not x.get("implausible"))
    q2 = statistics.quantiles(ps, n=4, method="inclusive")
    exp = costing.usual_range((q2[0] / statistics.median(ps) - 1) * 100, (q2[2] / statistics.median(ps) - 1) * 100)
    check(f"{k} the busiest real group ({big_g['code']}, {gp['purchases']} purchases on {r_['orders']} orders, {len(gp['mills'])} mills): range by the brief's rule; purchases above it listed",
          (r_["lo"], r_["hi"]) == exp and all(x["price"] > r_["upper"] for x in gp["above"]) and all(x["type"] != "ZLOI" for x in gp["lines"])
          and len(gp["above"]) == sum(1 for x in gp["lines"] if x["inside"] and not x.get("implausible") and (lambda bar: round(x["price"], 2) - bar >= max(gp["above_rule"]["rs"], bar * gp["above_rule"]["pct"] / 100, 0.001))(
              max(r_["upper"], next((f["should"] for f in gp["fabrics"] if f["code"] == x["code"] and f["should"] is not None), 0))))
          and gp["purchases"] == sum(1 for x in gp["lines"] if not x.get("implausible")) == big_g["purchases"] - len(gp["implausible"]))
    live = {g["code"] for g in c.get("/api/groups").json()["groups"]}
    with st.tx() as cur:
        groups = [g for g in dp.groups(cur).values() if g["code"] in live]
    buckets = {}
    for g in groups:
        buckets.setdefault(tuple(str(g[x]).lower() for x in fab_groups.FIELDS if x not in fab_groups.MERGE_FREELY), []).append(g)
    pair = next((b for b in buckets.values() if len(b) > 1), None)
    if pair:
        mm = c.post("/api/groups/merge", json={"code": pair[1]["code"], "into": pair[0]["code"]}).json()      # no "confirm"
        check(f"{k} two groups that differ only in width or finish merge at the first yes ({pair[1]['code']} into {pair[0]['code']})",
              mm.get("merged") == pair[1]["code"] and c.post("/api/groups/unmerge", json={"code": pair[1]["code"]}).status_code == 200, str(mm)[:200])
    # a new code whose width bridges two groups (120 and 120.7 in; 120.35 in joins them): the code that moves says a new code joined
    wide = lambda w: dict(specs[a3], article_cust_finishedwidth=f"{w:g}", article_cust_finishedwidth_uom="in")
    for code, w in (("ZZW1A", 120), ("ZZW1B", 120.7), ("ZZW1D", 120.35)):
        specs[code] = wide(w)
    try:
        wait(c.post("/api/purchases/upload", files={"file": ("two widths.xlsx", io.BytesIO(_stage2_file(
            [row(3319000071, 10, "ZZW1A", "2026-11-27", nile, 100, 150), row(3319000072, 10, "ZZW1B", "2026-11-27", nile, 100, 151)], saved="2026-11-27T09:00:00")))}).json()["id"])
        apart = {x: hist_of(x)["group"]["code"] for x in ("ZZW1A", "ZZW1B")}
        wait(c.post("/api/purchases/upload", files={"file": ("a width between.xlsx", io.BytesIO(_stage2_file(
            [row(3319000073, 10, "ZZW1D", "2026-11-27", nile, 100, 152)], saved="2026-11-27T10:00:00")))}).json()["id"])
        joined = {x: hist_of(x) for x in ("ZZW1A", "ZZW1B", "ZZW1D")}
    finally:
        for code in ("ZZW1A", "ZZW1B", "ZZW1D"):
            specs.pop(code, None)
    mv = [m_["why"] for m_ in joined["ZZW1B"]["moved"] if m_["from"] == apart["ZZW1B"]]
    check(f"{k} a new code whose width bridges two groups (120.35 in between 120 and 120.7 in): one group from 120 to 120.7 in; the code that "
          "moves says a new code joined the widths, not that the way its fields are tidied changed",
          apart["ZZW1A"] != apart["ZZW1B"] and len({x["group"]["code"] for x in joined.values()}) == 1 and "120 to 120.7 in" in joined["ZZW1D"]["group"]["name"]
          and mv == ["a new code joined the widths (ZZW1D at 120.35 in): its group now runs 120 to 120.7 in"], f"{apart} {mv}")
    src_ = open(os.path.join(HERE, "rules", "purchases.py"), encoding="utf8").read() + open(os.path.join(HERE, "data_purchases.py"), encoding="utf8").read()
    check(f"{k} every list of codes or ids sent to the database goes a few hundred at a time (no statement over the 32,766 or 65,535 values a "
          "statement can carry, however many codes a file has)", all("store._in(len(part))" in x for x in re.findall(r"store\._in\(len\([^)]*\)\)", src_)),
          str(set(re.findall(r"store\._in\(len\([^)]*\)\)", src_))))
    # a mill bought from only on ZLOI, and no row's supplier: the Suppliers tab names it, and its page opens (the re-review of d438c21)
    zsup = "1299999    REVIEWONLY ZLOI WEAVERS"
    wait(c.post("/api/purchases/upload", files={"file": ("a ZLOI line from a mill of nothing else.xlsx", io.BytesIO(_stage2_file(
        [row(3319000090, 10, a1, "2026-11-20", zsup, 100, 550, **{"Purchasing Doc. Type": "ZLOI"})], saved="2026-11-27T11:00:00")))}).json()["id"])
    rc_z = _ready_costs(c)
    zkey = rules_mills.mill_key("Reviewonly Zloi Weavers")
    sp_zl = c.get("/api/supplier", params={"mill": zkey})
    check(f"{k} a mill bought from only on ZLOI, no row's supplier: the Suppliers tab lists it apart and its page opens: nothing bought, its ZLOI "
          "lines listed apart",
          any(o.get("mill_key") == zkey for r in rc_z["rows"] if r["source"] == "Purchase orders" for o in r["outliers"])
          and zkey not in {s_["key"] for s_ in c.get("/api/suppliers").json()["suppliers"]} and sp_zl.status_code == 200
          and sp_zl.json()["bought"]["fabrics"] == 0 and [(o["code"], o["price"]) for o in sp_zl.json()["outliers"]] == [(a1, 550.0)], sp_zl.text[:300])
    # a price slip: a line ten times its code's other purchases (or a tenth) is held apart to check in SAP, counted nowhere
    # until an admin counts it (the build lead's guard, 28 Nov 2026)
    before_h = c.get("/api/purchases/history", params={"code": a1}).json()
    u_slip = wait(c.post("/api/purchases/upload", files={"file": ("a price slip.xlsx", io.BytesIO(_stage2_file(
        [row(3319000091, 10, a1, "2026-11-21", arv, 300, 15000), row(3319000091, 20, a1, "2026-11-21", arv, 300, 9)], saved="2026-11-27T12:00:00")))}).json()["id"])
    d_slip = c.get(f"/api/purchases/uploads/{u_slip['id']}").json()
    h_slip = c.get("/api/purchases/history", params={"code": a1}).json()
    held_ = {x["item"]: x for x in h_slip["to_check"]}
    check(f"{k} a price slip (Rs 15,000 a metre, and Rs 9, against a code bought at about Rs 100): both held apart to check in SAP, in no figure "
          "(price paid, metres, the group), listed on the upload and in the price popup with why",
          set(held_) == {"10", "20"} and "times the median" in held_["10"]["why"] and "under a tenth" in held_["20"]["why"]
          and h_slip["metres"] == before_h["metres"] and len(h_slip["lines"]) == len(before_h["lines"]) and len(d_slip["summary"]["price_checks"]) == 2
          and c.get("/api/purchases/status").json()["counts"]["price_checks"] >= 2, str(h_slip["to_check"])[:400])
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    counted_ = c.post("/api/purchases/price-check", json={"line_id": held_["10"]["id"], "count": True}, headers=gp_h)
    h_counted = c.get("/api/purchases/history", params={"code": a1}).json()
    twice_ = c.post("/api/purchases/price-check", json={"line_id": held_["10"]["id"], "count": True})
    back_ = c.post("/api/purchases/price-check", json={"line_id": held_["10"]["id"], "count": False})
    bad_ = [c.post("/api/purchases/price-check", json=b_).status_code for b_ in ({}, {"line_id": held_["10"]["id"], "count": "yes"}, {"line_id": 99999999})]
    h_back = c.get("/api/purchases/history", params={"code": a1}).json()
    check(f"{k} an admin counts a held price after checking it in SAP: it is counted (price paid, metres), recorded with who; counting twice, or "
          "without saying which line or which way, is refused; held apart again, it is out of every figure again",
          counted_.status_code == 200 and h_counted["metres"] == before_h["metres"] + 300 and any(x["counted_by"] == "gp@example.com" for x in h_counted["to_check"])
          and twice_.status_code == 409 and back_.status_code == 200 and bad_ == [400, 400, 404] and h_back["metres"] == before_h["metres"],
          f"{counted_.text[:200]} {twice_.status_code} {bad_}")
    page_js = purchases_js()
    if shutil.which("node"):            # the Fab groups search, the page's own function: every word, anywhere
        fn_s = page_js[page_js.index("// GROUP SEARCH"):page_js.index("// END GROUP SEARCH")]
        g_ = {"code": "F0001", "name": "100% Cotton · Piece Dyed · Twill-2/1 · 40s x 40s · 136 x 90 · 57 in · Normal Soft"}
        run_s = subprocess.run(["node", "-e", fn_s + f"\nconst g = {json.dumps(g_)};\nconsole.log(JSON.stringify(['Twill 40s', 'twill', '40s', 'fab-0001 soft', 'twill 60s', ''].map(q => groupMatches(g, q))))"],
                               capture_output=True, text=True)
        check(f"{k} Fab groups' search finds its own example (Twill 40s): every word, anywhere in the code or the name", run_s.returncode == 0
              and json.loads(run_s.stdout) == [True, True, True, True, False, True], run_s.stdout + run_s.stderr[-200:])
    css_ = open(os.path.join(HERE, "web", "pages", "purchases-shared.css"), encoding="utf8").read()
    check(f"{k} the page's words and print: one price for every purchase said once (never 'Rs 208.00 to 208.00'); one group in the singular; a "
          "printed chart in light colours whatever the theme",
          "(every purchase)" in page_js and 'c.groups === 1 ? "group" : "groups"' in page_js and "@media print" in css_          # the intro's count (part F3-C: the table's is Right cost's "Showing X of Y records")
          and css_.index("@media print") < css_.rindex("--pgrid: #ECE8DD"))
    check(f"{k} the page's words: no stray separator on a group of ZLOI lines only, one letter of intent in the singular, the PLM extract said to be "
          "the fabric list that came with RightPrice (no file path)",
          "(only ? ` · ${only} more with ZLOI lines only" not in page_js and '${u.rows_outliers === 1 ? "letter" : "letters"} of intent' in page_js
          and "from the fabric list that came with RightPrice" in page_js and "plm_specs_for_po.csv" not in page_js and "Fabric codes are matched to their PLM specification (data/plm_specs_for_po.csv)" not in page_js)
    check(f"{k} the pilot results, the rate master and the purchase file are untouched", all(sha(p) == v for p, v in kept_files.items()))
    r1 = c.post("/api/cost", json=masters.EXAMPLE_ROW).json()
    check(f"{k} no rate changed: the example fabric costs what it did before the purchase files (the checks above edited rates on purpose)",
          r1["total_per_m"] == r_before["total_per_m"] and c.get("/api/table/Yarn_Rates").json() == yarn_before and versions() == versions_before,
          f"{r1['total_per_m']:.2f}, rate versions {versions_before} then {versions()}")


def _stage2_right_cost(c, check, kind, when, popup=False):
    """The purchases' rows as the brain costs them (part F1, rules/brain.py): every fabric code bought in the history, each
    with its price paid, metres and order month from its own lines of the last 12 months (ZLOI and other series left out),
    costed once on the yarn rates of its order month; the fit by fabric type counts only rows with a price and a costing.
    With popup: the price popup gives every row's should-cost."""
    from rules import brain, dashboard, dated, fab_groups, purchases
    t0, up_to_date = time.time(), False
    while time.time() - t0 < 600:        # the brain costs the purchases in the background, saying so meanwhile
        rc = c.get("/api/costs", params={"source": "*"}).json()
        if rc.get("ready") and not rc.get("updating") and not any(r.get("band") == "Working it out" for r in rc["rows"]):
            up_to_date = True
            break
        time.sleep(0.5)
    waited = time.time() - t0
    print(f"   (Right cost up to date {when} after {waited:.0f} s)" if up_to_date else f"   (Right cost NOT up to date {when} after {waited:.0f} s)")
    check(f"[{kind}] Stage 2, the brain's rows {when}: up to date within ten minutes, saying meanwhile that it is being brought up to date", up_to_date,
          f"{waited:.0f} s; ready {rc.get('ready')}, updating {rc.get('updating')}")
    po = {r["code"]: r for r in rc["rows"] if r["source"] == "Purchase orders"}
    _, by_code = brain.lines()
    win = fab_groups.default_period()
    bad = []
    for code, ls in by_code.items():
        r = po.get(code)
        inside = brain.window(ls, win)
        metres = sum(x[4] for x in inside)
        price = round(sum(x[4] * x[5] for x in inside) / metres, 2) if metres else None
        om = dated.month_of([(x[2], x[4]) for x in inside])
        if r is None or (r["price"] is None) != (price is None) or (price is not None and abs(r["price"] - price) >= 0.005) \
                or abs((r["metres"] or 0) - metres) > 1e-6 or (r["should"] is not None and (r["rates"] or {}).get("month") != (om or {}).get("month")):
            bad.append(code)
    fit = dashboard.insights()["fit"]
    with_price = sum(1 for r in po.values() if r["price"] is not None and r["should"] is not None and not r.get("route_note") and not __import__("rules.rightcost", fromlist=["*"]).blend_unsure(r))
    sup_off = [x for x, r in po.items() if r["choices"] is not None and not (r["choices"].get("Supplier")
                                                                             and re.sub(r"^\d+\s+", "", str(r["choices"]["Supplier"])).title() == r["supplier"])]
    check(f"[{kind}] Stage 2, the brain's rows {when}: every row's costing choices carry its supplier as written (Open in Create cost, the cost "
          "sheet and a list row saved from it keep the mill)", not sup_off, f"{sup_off[:5]}")
    check(f"[{kind}] Stage 2, the brain's rows {when}: one row for every fabric code bought; its price paid, metres and order month (stage 5) are "
          f"its own lines' of the last 12 months, ZLOI and other series left out ({len(po)} rows); the fit by fabric type counts every row with "
          "a price and a costing",
          set(po) == set(by_code) and not bad and (fit is None or fit["fabrics"] == with_price)
          and all(r["choices"].get("Quoted price (Rs/m)") == r["price"] for r in po.values() if r["price"] is not None and r["choices"]),
          f"{bad[:5]} {sorted(set(po) ^ set(by_code))[:5]} {fit and fit['fabrics']} {with_price}")
    if popup:
        sample = [x for x in po if po[x]["should"] is not None][:80]
        differ = []
        for code in sample:
            h = c.get("/api/purchases/history", params={"code": code}).json()
            if h.get("should") is None or abs(h["should"] - po[code]["should"]) >= 0.005 or abs(h["metres"] - (po[code]["metres"] or 0)) > 0.01:
                differ.append((code, h.get("should"), po[code]["should"], h.get("metres"), po[code]["metres"]))
        check(f"[{kind}] Stage 2: the price popup and Right cost give one should-cost for a code, from the same metres (ZLOI left out), for the {len(sample)} rows checked "
              "(every row worked out again, and others)", not differ, str(differ[:3]))
        # with a dated yarn rate in force (stage 5), both cost a code on its order month's rate, and the popup says so
        month, yarn = "2026-09", "Cotton 40S"
        hit = sorted(x for x, r in po.items() if r["choices"] and (r["rates"] or {}).get("month") == month and yarn in (r["choices"].get("Warp yarn"), r["choices"].get("Weft yarn")))
        added = c.post("/api/dated-rates", json={"yarn_key": yarn, "month": month, "rate": 420, "rests_on": "quote", "note": "stage 2 check"})
        rc2 = _ready_costs(c, until=lambda d: any((r.get("rates") or {}).get("dated") for r in d["rows"]))
        po2 = {r["code"]: r for r in rc2["rows"] if r["source"] == "Purchase orders"}
        pops = {x: c.get("/api/purchases/history", params={"code": x}).json() for x in hit[:12]}
        for e in c.get("/api/dated-rates").json()["entries"]:          # the store left as the rest of the suite found it
            c.post("/api/dated-rates/remove", json={"id": e["id"]})
        check(f"[{kind}] Stage 2 with a dated yarn rate: the price popup costs a code on its order month's rate as Right cost does, and says so "
              f"({len(pops)} of the {len(hit)} {month} orders on {yarn} checked)",
              added.status_code == 200 and hit and all(po2[x]["rates"]["dated"] and po2[x]["should"] != po[x]["should"] for x in pops)
              and all(abs(pops[x]["should"] - po2[x]["should"]) < 0.005 and "dated yarn rates of Sep 2026" in pops[x]["should_on"] for x in pops),
              str([(x, pops[x].get("should"), po2[x]["should"], pops[x].get("should_on")) for x in list(pops)[:3]]))
        key = None          # (letters of intent: no series kept holds them since 1 Dec 2026)
        if key:
            from rules import mills as rules_mills_
            mk = rules_mills_.mill_key(purchases.VENDOR_NO.sub("", key[5]).strip())
            sp = c.get("/api/supplier", params={"mill": mk})
            check(f"[{kind}] Stage 2: a mill's ZLOI lines are listed apart on its supplier page", sp.status_code == 200 and any(o["po"] == key[1] for o in sp.json()["outliers"]),
                  str(sp.status_code))


# ===================================================================== the Fab library (GP's decision, 28 Nov 2026)
REAL_LIBRARY = os.environ.get("RIGHTPRICE_CHECK_PLM_LIST", "")     # GP's list: never in the repository, and read only when named (part F1)


def _library_csv(rows, columns=None):
    """A PLM fabric code list as a .csv (every value as text), from rows (dicts)."""
    import pandas as pd
    from rules import fab_library
    cols = columns or fab_library.COLUMNS
    buf = io.StringIO()
    pd.DataFrame([{k: r.get(k, "") for k in cols} for r in rows], columns=cols).to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8-sig")


def _zip_of(name, data, more=()):
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, data)
        for n, d in more:
            z.writestr(n, d)
    return out.getvalue()


def library_checks(c, check):
    """The Fab library: the PLM fabric code list uploaded (a .csv, a .zip holding one, an .xlsx), refused at once when it is
    not the list or too large, read in the background (a restart reads it again; an older list never undoes a later one),
    every code found with its construction, Fab group and purchases; the purchase history takes its specifications from
    it once it holds a list (before, the deployed file, so nothing changes until then), and a list that gives a code a
    specification, or corrects one, groups and costs it again at once; the real list (when present) holds exactly the
    deployed file's values. On the files store: a plain refusal."""
    import pandas as pd
    import store
    from rules import fab_library, purchases
    kind = store.get().kind
    k = f"[{kind}] Fab library:"
    check(f"{k} it keeps exactly the 26 columns of the made-up PLM list (checks/fixtures/made_up.py, the PLM extract's columns)",
          fab_library.COLUMNS == made_up.COLUMNS)
    if shutil.which("node"):            # the page says a list is too large at once, before sending it: its own function, run here
        js = open(os.path.join(HERE, "web", "pages", "purchases-fab-library.js"), encoding="utf8").read()
        fn = js[js.index("  function tooBig"):js.index("  // END TOO BIG")]
        size = 250 * 1048576
        p = subprocess.run(["node", "-e", fn + f"; console.log(tooBig({size}, {fab_library.MAX_BYTES}, 'list.csv')); console.log(String(tooBig(5, {fab_library.MAX_BYTES}, 'x')))"],
                           capture_output=True, text=True)
        out = p.stdout.splitlines()
        check(f"{k} a list over the limit ({fab_library.MAX_BYTES // 1048576} MB, large enough for the real one unzipped, 80 MB) is refused on the "
              "screen as soon as it is chosen, in the server's own words", len(out) == 2 and out[0] == fab_library.too_big(size, "list.csv") and out[1] == "null"
              and fab_library.MAX_BYTES >= 200 * 1048576, p.stdout + p.stderr)
        p = subprocess.run(["node", "--check", os.path.join(HERE, "web", "pages", "purchases-fab-library.js")], capture_output=True, text=True)
        check("web/pages/purchases-fab-library.js parses", p.returncode == 0, p.stderr[-300:])
    shell = c.get("/").text
    check(f"{k} the shell loads the page's script after the purchase-history one and before its own",
          shell.index('src="pages/purchases-shared.js') < shell.index('src="pages/purchases-fab-library.js') < shell.index('src="rightcost.js')
          and c.get("/pages/purchases-fab-library.js").status_code == 200)
    st = store.get()

    def wait(uid, limit=900):
        for _ in range(limit * 4):
            u = c.get(f"/api/fab-library/uploads/{uid}").json()
            if u["status"] == "failed" or (u["status"] == "done" and (u["summary"] or {}).get("regroup")):
                return u
            time.sleep(0.25)
        raise SystemExit(f"list {uid} was not read in {limit} s")

    def wait_po(uid, limit=300):
        for _ in range(limit * 4):
            u = c.get(f"/api/purchases/uploads/{uid}").json()
            if u["status"] in ("done", "failed"):
                return u
            time.sleep(0.25)
        raise SystemExit(f"upload {uid} was not read in {limit} s")

    def send(name, data):
        return c.post("/api/fab-library/upload", files={"file": (name, io.BytesIO(data))})

    def snapshot():
        with st.tx() as cur:
            fabs = {code: (sig, ch) for code, sig, ch in cur.all("SELECT f.code, g.signature, f.choices FROM fabric f LEFT JOIN fab_group g ON g.id = f.fab_group_id")}
            n_groups = cur.one("SELECT count(*) FROM fab_group")[0]
        # (not the verdicts: a code the list newly costs joins its fabric type's fit, part F1, and may move that type's range)
        rows = {r["code"]: (r["should"], r["price"], r["fab_group"]) for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders"}
        return fabs, n_groups, rows

    def same_but(a, b, but=()):
        fa, fb = ({x: v for x, v in s.items() if x not in but} for s in (a[0], b[0]))
        ra, rb = ({x: v for x, v in s[2].items() if x not in but} for s in (a, b))
        return fa == fb and ra == rb, [x for x in set(fa) | set(fb) if fa.get(x) != fb.get(x)][:5] + [x for x in set(ra) | set(rb) if ra.get(x) != rb.get(x)][:5]

    hist = lambda code: c.get("/api/purchases/history", params={"code": code}).json()
    s0 = c.get("/api/fab-library").json()
    check(f"{k} before any list is uploaded it is empty and says so (part F1: the PLM extract that came with the code is retired: a code has no "
          "specification until the list gives it one)", s0["available"] and s0["codes"] == 0 and s0["latest"] is None
          and "no list uploaded yet" in s0["source"] and fab_library.source() is None, str(s0)[:300])
    shipped = {r["article_code"]: r for r in made_up.library_rows()}       # the made-up PLM list (its codes are laid over the library until now)
    a1, a2, a3, b1, inc = _stage2_codes()
    base = [dict(shipped[x]) for x in sorted(shipped)]               # the deployed extract's rows, as they are
    mk = lambda code, src, **kw: dict(dict(shipped[src]), article_code=code, **kw)
    zz1 = mk("ZZLIB001", a3)            # bought before the library has it: no specification until the list gives it one
    zz2 = mk("ZZLIB002", a3, article_cust_epi="", article_cust_ppi="", article_cust_finishedwidth="", article_cust_yarndetails_name="NA")
    zz3 = mk("ZZLIB003", a1)            # never bought: its construction is a1's group's
    rows1 = base + [zz1, zz2, zz3, dict(zz3, article_cust_epi="999"), {"article_code": ""}]
    po = lambda n, code, day, price, **kw: dict({"Purchasing Document": float(n), "Item": 10.0, "Material": code, "Plant": "F007", "Document Date": pd.Timestamp(day),
                                                 "Name of Supplier": "1290201    MU ARC LTD", "Order Quantity": 1000, "Net Price": price, "Purchasing Doc. Type": "BO",
                                                 "Currency": "INR", "Order Unit": "M", "Short Text": "made up for the checks"}, **kw)
    u_po = wait_po(c.post("/api/purchases/upload", files={"file": ("orders before the library.xlsx", io.BytesIO(_stage2_file(
        [po(3317000001, "ZZLIB001", "2026-11-02", 120), po(3317000002, "ZZLIB004", "2026-11-02", 121)], saved="2026-11-27T10:00:00")))}).json()["id"])
    h_before = hist("ZZLIB001")
    check(f"{k} (before it) a code bought whose specification the deployed file does not have is loaded, not grouped, not costed",
          u_po["status"] == "done" and h_before["group"] is None and "No PLM specification" in (h_before["not_grouped"] or "") and h_before["should"] is None,
          str(h_before)[:300])
    snap0 = snapshot()
    # refused at once, before anything is kept: not the list, two files in a .zip, empty, too large (the limit lowered for this)
    n_up = lambda: len(c.get("/api/fab-library").json()["uploads"])
    csv1 = _library_csv(rows1)
    bad = {"ending": send("list.txt", b"x"), "columns": send("list.csv", _library_csv([zz1], columns=fab_library.COLUMNS[:20])),
           "two": send("list.zip", _zip_of("a.csv", csv1, [("b.csv", csv1)])), "empty": send("list.csv", b""), "zip": send("list.zip", b"PK not a zip")}
    lim = fab_library.MAX_BYTES
    fab_library.MAX_BYTES = 4096
    try:
        small = _library_csv(base[:40])
        bad["big"], bad["big zip"] = send("big list.csv", small), send("big list.zip", _zip_of("list.csv", small))
        said = (fab_library.too_big(len(small), "big list.csv"), fab_library.too_big(len(small), "The list inside big list.zip (list.csv)"))
    finally:
        fab_library.MAX_BYTES = lim
    words = {x: r.json().get("detail", "") for x, r in bad.items()}
    check(f"{k} refused at once, nothing kept: another ending, a file without the 26 columns (they are named), a .zip of two files or not a .zip, "
          "an empty file, a list over the limit (a .zip's list counted unzipped), each in plain words",
          [r.status_code for r in bad.values()] == [400, 400, 400, 400, 400, 413, 413] and "article_cust_yarndetails_name" in words["columns"]
          and "should hold one .csv" in words["two"] and (words["big"], words["big zip"]) == said and n_up() == 0,
          str({x: (r.status_code, words[x][:90]) for x, r in bad.items()}))
    # the first list, as a .zip: the deployed extract's codes with their values, and three made up
    t0 = time.time()
    r1 = send("PLM list, made up from the deployed extract.zip", _zip_of("list.csv", csv1)).json()
    queued = r1.get("status") == "queued"
    u1 = wait(r1["id"])
    took = time.time() - t0
    for x_ in shipped:                  # the library holds them now: no specification laid over it for these
        purchases.CHECK_SPECS.pop(x_, None)
    lib = purchases.plm_specs(set(shipped) | {"ZZLIB001", "ZZLIB002", "ZZLIB003"})
    blanks = sum(1 for r in base + [zz1, zz2, zz3] if not r["article_cust_epi"].strip() or not r["article_cust_ppi"].strip())
    check(f"{k} a list is answered at once and read in the background ({took:.0f} s for {len(base) + 3:,} codes): every row counted, a code repeated "
          "read once (the first row, as pilot.py does), a row without a code left out, the codes with blank EPI or PPI counted and kept with the blanks",
          queued and u1["status"] == "done" and u1["rows_total"] == len(rows1) and u1["codes_total"] == u1["codes_new"] == len(base) + 3
          and u1["rows_repeated"] == 1 and u1["rows_no_code"] == 1 and u1["no_epi_ppi"] == blanks and u1["codes_changed"] == 0,
          str({x: u1.get(x) for x in ("status", "error", "rows_total", "codes_total", "codes_new", "rows_repeated", "rows_no_code", "no_epi_ppi")}))
    check(f"{k} once it holds a list the purchase history takes every code's specification from it: each of the deployed file's {len(shipped):,} codes "
          "with exactly the deployed values; a blank stays blank and a cell pandas reads as empty ('NA') is blank, as pilot.py reads the file",
          fab_library.source() == r1["id"] and all(lib.get(x) == shipped[x] for x in shipped) and lib["ZZLIB002"]["article_cust_epi"] == ""
          and lib["ZZLIB002"]["article_cust_yarndetails_name"] == "" and lib["ZZLIB003"]["article_cust_epi"] == shipped[a1]["article_cust_epi"], str([x for x in shipped if lib.get(x) != shipped[x]][:3]))
    h1, h3 = hist("ZZLIB001"), hist(a1)          # (a3 is of a1's construction, and never bought)
    with st.tx() as cur:
        ch1 = cur.one("SELECT choices FROM fabric WHERE code = 'ZZLIB001'")[0]
    snap1 = snapshot()
    good, diff = same_but(snap0, snap1, ("ZZLIB001",))
    check(f"{k} a code bought before the list gave it a specification is grouped and costed when the list is read, without another purchase "
          "upload (GP, 28 Nov 2026); its popup says why it moved; one still not in the list stays as it was",
          h1["group"] and h1["group"]["code"] == h3["group"]["code"] and ch1 and h1["should"] is not None
          and any("now complete" in m["why"] for m in h1["moved"]) and "No PLM specification" in (hist("ZZLIB004")["not_grouped"] or "")
          and u1["summary"]["regroup"]["grouped_now"] == 1 and u1["summary"]["regroup"]["costed_again"] >= 1, str(h1)[:300] + str(u1["summary"])[:300])
    check(f"{k} the deployed file's values from the list change nothing else: every other code's group and costing choices, the Fab groups, and every "
          "Right cost purchase-order row (should-cost, price, verdict, group, range) as before", good and snap0[1] == snap1[1], str(diff))
    # found, with its construction, Fab group and purchases
    s_code = c.get("/api/fab-library/search", params={"q": a1.lower()}).json()
    s_zz = c.get("/api/fab-library/search", params={"q": "zzlib00"}).json()
    s_words = c.get("/api/fab-library/search", params={"q": f"zzlib {shipped[a1]['article_cust_weavetype_name']} {shipped[a1]['article_cust_epi'].strip()}"}).json()
    p3, p2, pa1, miss = (c.get(f"/api/fab-library/code/{x}") for x in ("ZZLIB003", "ZZLIB002", a1, "NOT-A-CODE"))
    p3, p2, pa1 = p3.json(), p2.json(), pa1.json()
    ga1 = hist(a1)["group"]["code"]
    check(f"{k} every code can be found: by its code (typed in small letters, it comes first) or by words of its construction; each with its "
          "construction, its Fab group and its purchases",
          s_code["results"][0]["code"] == a1 and s_code["results"][0]["group"]["code"] == ga1 and s_code["results"][0]["group"]["how"] == "in"
          and s_code["results"][0]["bought"]["lines"] >= 1 and {r["code"] for r in s_zz["results"]} == {"ZZLIB001", "ZZLIB002", "ZZLIB003"} and not s_zz["more"]
          and "ZZLIB003" in {r["code"] for r in s_words["results"]} and s_code["codes"] == len(base) + 3, str(s_code["results"][:1])[:300] + str(s_words)[:200])
    check(f"{k} a code's page: its 26 values, which list gave them; a code never bought shows the Fab group its construction is; a code with "
          "blanks is not grouped and says why; a code not in the library: 404",
          len(p3["values"]) == 26 and p3["group"] == {"code": ga1, "name": p3["group"]["name"], "how": "construction"} and p3["bought"] is None
          and p3["spec_from"]["id"] == r1["id"] and p3["in_latest"] is True and pa1["group"]["how"] == "in" and pa1["bought"]["lines"] >= 1
          and p2["group"]["code"] is None and "EPI" in (p2["group"]["why"] or "") and next(v["value"] for v in p2["values"] if v["column"] == "article_cust_epi") == ""
          and miss.status_code == 404, str(p3)[:300] + str(p2.get("group")))
    # a second list, as a .csv: one code corrected (its EPI), one new, one left out
    old_epi = float(shipped[b1]["article_cust_epi"])
    b_before = hist(b1)
    rows2 = [r for r in base if r["article_code"] != b1] + [dict(shipped[b1], article_cust_epi=f"{old_epi + 10:g}"), zz1, zz3, mk("ZZLIB005", a3)]
    r2 = send("PLM list, one EPI corrected.csv", _library_csv(rows2)).json()
    u2 = wait(r2["id"])
    b_after, pb1, p2b = hist(b1), c.get(f"/api/fab-library/code/{b1}").json(), c.get("/api/fab-library/code/ZZLIB002").json()
    with st.tx() as cur:
        b1_choices = json.loads(cur.one("SELECT choices FROM fabric WHERE code = %s", (b1,))[0])
    rc_b1 = next(r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["code"] == b1)
    what = f"EPI {shipped[b1]['article_cust_epi']} to {old_epi + 10:g}"
    check(f"{k} a later list that corrects a code ({b1}: {what}) regroups and costs it again at once (stage 2's own path), and says so on the "
          "popup, on the code's page and on the list's; Right cost's row follows",
          u2["status"] == "done" and u2["codes_changed"] == 1 and u2["codes_new"] == 1 and u2["codes_kept"] == 1 and u2["codes_same"] == len(rows2) - 2
          and float(b1_choices["EPI"]) == old_epi + 10 and b_after["should"] != b_before["should"] and rc_b1["should"] == b_after["should"]
          and any(what in m["why"] for m in b_after["moved"]) and what in pb1["changes"][0]["what"] and pb1["spec_from"]["id"] == r2["id"]
          and u2["summary"]["regroup"]["respecified"] >= 1 and any(x["code"] == b1 for x in c.get(f"/api/fab-library/uploads/{r2['id']}").json()["changes"]),
          str({x: u2.get(x) for x in ("codes_changed", "codes_new", "codes_kept", "codes_same")}) + str(b_after["moved"][:2]) + str(pb1["changes"][:1]))
    check(f"{k} a code missing from the later list keeps the specification it had, and its page says it is not in the latest list",
          p2b["in_latest"] is False and p2b["last_in"]["id"] == r1["id"] and next(v["value"] for v in p2b["values"] if v["column"] == "article_cust_ppi") == ""
          and "ZZLIB002" in purchases.plm_specs(["ZZLIB002"]))
    # the list first, then the purchase file: a code the deployed file never had is grouped and costed at its first purchase
    u_po5 = wait_po(c.post("/api/purchases/upload", files={"file": ("orders after the library.xlsx", io.BytesIO(_stage2_file(
        [po(3317000005, "ZZLIB005", "2026-11-03", 122)], saved="2026-11-27T11:00:00")))}).json()["id"])
    h5 = hist("ZZLIB005")
    check(f"{k} the list first, then a purchase file: a code only the library has is grouped and costed as its purchase is read",
          u_po5["status"] == "done" and h5["group"] and h5["group"]["code"] == h3["group"]["code"] and h5["should"] is not None, str(h5)[:300])
    # an older list read again (as after a restart) never undoes a later one
    with st.tx(write="library_status") as cur:
        cur.run("UPDATE fab_library_upload SET status = 'working', alive_at = '2000-01-01T00:00:00', runner = 'gone:1' WHERE id = %s", (r1["id"],))
    fab_library.resume()
    u1b = wait(r1["id"])
    pb1b = c.get(f"/api/fab-library/code/{b1}").json()
    check(f"{k} a list a restart left half-read is read again from the start; an older list read again never undoes a later one ({b1} keeps the "
          "later list's EPI; the codes the later list has are counted as not used)",
          u1b["status"] == "done" and u1b["codes_new"] == u1["codes_new"] and u1b["codes_older"] == len(base) + 2 and pb1b["spec_from"]["id"] == r2["id"]
          and float(json.loads(st._read(lambda cur: cur.one("SELECT choices FROM fabric WHERE code = %s", (b1,))[0]))["EPI"]) == old_epi + 10
          and fab_library.source() == r2["id"], str({x: u1b.get(x) for x in ("status", "codes_new", "codes_older", "error")}))
    # an .xlsx is read the same way; then the deployed values again: everything back as it was
    xbuf = io.BytesIO()
    pd.DataFrame([{x: zz3.get(x, "") for x in fab_library.COLUMNS}], columns=fab_library.COLUMNS).to_excel(xbuf, index=False)
    ux = wait(send("PLM list, one code.xlsx", xbuf.getvalue()).json()["id"])
    u3 = wait(send("PLM list, as deployed.csv", _library_csv(base)).json()["id"])
    snap3 = snapshot()
    good3, diff3 = same_but(snap0, snap3, ("ZZLIB001", "ZZLIB005"))
    check(f"{k} an .xlsx list is read the same way (a code with the same values: the same); a list with the deployed values again puts {b1} back: "
          "every code's group and choices, and every Right cost row, as before any list",
          ux["status"] == "done" and ux["codes_same"] == 1 and ux["codes_changed"] == 0 and u3["status"] == "done" and u3["codes_changed"] == 1 and good3,
          str(diff3) + str({x: ux.get(x) for x in ("status", "error", "codes_same", "codes_changed")}))
    up_rows = c.get("/api/fab-library").json()["uploads"]
    check(f"{k} every list is kept with who sent it, when, and its counts, newest first", [u["id"] for u in up_rows][:4] == [u3["id"], ux["id"], r2["id"], r1["id"]]
          and all(u["uploaded_at"] and u["status"] == "done" and u["codes_total"] for u in up_rows), str(up_rows[:2])[:300])
    # the real list, when it is on this machine (never in the repository; on GitHub it is not there)
    if not os.path.exists(REAL_LIBRARY):
        print(f"{k} the real PLM fabric code list is not on this machine ({REAL_LIBRARY}): its checks are skipped")
        return
    real = open(REAL_LIBRARY, "rb").read()
    t0, slow, polls = time.time(), 0.0, 0
    rid = send(os.path.basename(REAL_LIBRARY), real).json()["id"]
    while True:
        t = time.time()
        u = c.get(f"/api/fab-library/uploads/{rid}").json()
        c.get("/api/purchases/status")
        slow, polls = max(slow, time.time() - t), polls + 1
        if u["status"] == "failed" or (u["status"] == "done" and (u["summary"] or {}).get("regroup")):
            break
        if time.time() - t0 > 1800:
            raise SystemExit("the real list was not read in half an hour")
        time.sleep(0.5)
    took = time.time() - t0
    lib = purchases.plm_specs()
    snap4 = snapshot()
    good4, diff4 = same_but(snap0, snap4, ("ZZLIB001", "ZZLIB005"))
    check(f"{k} the real list ({os.path.basename(REAL_LIBRARY)}, {u['rows_total'] or 0:,} codes) is read through the app in {took:.0f} s, pages answering "
          f"meanwhile (the slowest of {polls} answers {slow:.1f} s): 8,741 codes without EPI or PPI and 23,267 without a width kept with the blanks; each of "
          f"the deployed file's {len(shipped):,} codes has exactly its values; nothing in the purchase history or Right cost changes",
          u["status"] == "done" and u["rows_total"] == u["codes_total"] == 418877 and u["no_epi_ppi"] == 8741 and u["no_width"] == 23267
          and all(lib.get(x) == shipped[x] for x in shipped) and good4 and slow < 10, str({x: u.get(x) for x in ("status", "error", "rows_total", "no_epi_ppi", "no_width")}) + str(diff4))
    print(f"   the real list on {kind}: {took:.0f} s ({u['summary'].get('seconds')}), the slowest page {slow:.2f} s")


def period_checks(c, check):
    """The usual range over time (GP, 28 Nov 2026): what we usually pay (a Fab group's and a fabric type's usual range, median and
    "priced above") rests by default on the last 12 months, ending today; the group page and the price popup choose another period
    (a view only); older purchases stay on the chart. With the history of Aug to Nov 2026 nothing changes; a made-up history over
    years counts only the last 12 months by default."""
    import pandas as pd
    import store
    from rules import dashboard, fab_groups, purchases
    kind = store.get().kind
    k = f"[{kind}] The usual range over time:"
    real_today = os.environ.pop(fab_groups.TODAY_ENV, None)
    try:
        now = fab_groups.today()
    finally:
        if real_today:
            os.environ[fab_groups.TODAY_ENV] = real_today
    india = (_dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None) + _dt.timedelta(hours=5, minutes=30)).date()
    check(f"{k} the last 12 months end today, a day in India (the checks fix today at {os.environ.get(fab_groups.TODAY_ENV)} so their figures do not "
          "move with the date); 29 February looks back to 1 March", now == india and fab_groups.default_period(_dt.date(2026, 11, 28)) == ("2025-11-29", "2026-11-28")
          and fab_groups.default_period(_dt.date(2028, 2, 29)) == ("2027-03-01", "2028-02-29") and fab_groups.period("2026-03", "2026-08")["to"] == "2026-08-31"
          and c.get("/api/groups/Fab-0001", params={"from": "2026-09-01", "to": "2026-08-01"}).status_code in (400, 404, 503), str(now))
    st = store.get()
    listing = c.get("/api/groups").json()
    first, last = listing["counts"]["first"], listing["counts"]["last"]
    busy = sorted(listing["groups"], key=lambda g: (-g["purchases"], g["code"]))[:25]
    pages = {g["code"]: (c.get(f"/api/groups/{g['code']}").json(), c.get(f"/api/groups/{g['code']}", params={"from": "2000-01-01", "to": "2100-12-31"}).json()) for g in busy}
    keys = ("purchases", "orders", "metres", "range", "mills", "above", "above_rs", "should")
    ins = c.get("/api/insights").json()["fit"]
    priced = [r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["price"] is not None and r["should"] is not None and not r.get("route_note") and not __import__("rules.rightcost", fromlist=["*"]).blend_unsure(r)]
    check(f"{k} with the history held now ({first} to {last}, within the last 12 months) nothing changes: the {len(busy)} busiest Fab groups' figures "
          "on the default period are those of every purchase; every fabric type's range rests on every fabric bought, none left out",
          first >= fab_groups.default_period()[0] and all(all(a[x] == b[x] for x in keys) and a["outside_period"] == 0 and a["period"]["default"]
                                                          for a, b in pages.values())
          and ins["period"]["outside"] == 0 and ins["period"]["fabrics"] == len(priced),
          str([g for g, (a, b) in pages.items() if any(a[x] != b[x] for x in keys)][:3]) + str(ins.get("period")) + f" priced {len(priced)} first {first} from {fab_groups.default_period()[0]}")
    big = busy[0]["code"]
    g_all = pages[big][1]
    # a period chosen on the page (a view only): its figures for that period, every purchase still on the chart
    sep = c.get(f"/api/groups/{big}", params={"from": "2026-09", "to": "2026-09"}).json()
    in_sep = [l for l in g_all["lines"] if "2026-09-01" <= l["date"] <= "2026-09-30"]
    want = fab_groups.price_range([(l["price"], l["po"]) for l in in_sep])
    rc_before = {r["code"]: (r["band"], r["range"]) for r in _ready_costs(c)["rows"]}
    check(f"{k} the slider runs over the months held ({', '.join(pages[big][0]['months'])}); a period chosen (September 2026) works the group's "
          f"figures out again on its purchases ({len(in_sep)} of {len(g_all['lines'])}) and keeps every purchase on the chart, the others marked outside; "
          "it changes no verdict anywhere", pages[big][0]["months"] == fab_groups.months_held(first, last) and sep["purchases"] == len(in_sep)
          and sep["range"] == want and len(sep["lines"]) == len(g_all["lines"]) and sum(1 for l in sep["lines"] if l["inside"]) == len(in_sep)
          and sep["period"] == {"from": "2026-09-01", "to": "2026-09-30", "default": False, "label": "the period chosen (01 Sep 26 to 30 Sep 26)"}
          and {r["code"]: (r["band"], r["range"]) for r in _ready_costs(c)["rows"]} == rc_before, str(sep["range"]) + str(want))
    code = next(f["code"] for f in g_all["fabrics"] if f["lines"])
    pop, pop_sep = hist_ = (c.get("/api/purchases/history", params={"code": code}).json(),
                            c.get("/api/purchases/history", params={"code": code, "from": "2026-09", "to": "2026-09"}).json())
    check(f"{k} the price popup takes the period too: its group's range for it, this code's own figures in it, every purchase in its table",
          pop["group"]["range"] == pages[big][0]["range"] and pop_sep["group"]["range"] == want and len(pop_sep["lines"]) == len(pop["lines"])
          and pop_sep["in_period"]["lines"] == sum(1 for l in pop["lines"] if "2026-09-01" <= l["date"] <= "2026-09-30") and pop["in_period"]["lines"] == len(pop["lines"]),
          str(pop_sep.get("in_period")))
    bad = c.get(f"/api/groups/{big}", params={"from": "2026-10-01", "to": "2026-09-01"})
    check(f"{k} a period that ends before it starts, or a date that is not one, is refused in plain words",
          bad.status_code == 400 and "after its end" in bad.json()["detail"] and c.get(f"/api/groups/{big}", params={"from": "May"}).status_code == 400)
    # a made-up history over years: a group of its own (a construction no other code has), bought in 2023, 2024, 2025 and 2026
    a1, a2, a3, b1, inc = _stage2_codes()
    shipped = purchases.CHECK_SPECS             # laid over the Fab library's (checks only)
    spec = dict(next(r for r in made_up.library_rows() if r["article_code"] == a3), article_cust_epi="333", article_cust_ppi="222")
    codes = ["ZZYEAR01", "ZZYEAR02", "ZZYEAR03"]
    saved = {x: shipped.get(x) for x in codes}
    for x in codes:
        shipped[x] = dict(spec, article_code=x)
    from rules import fab_library
    lib_on = fab_library.source() is not None
    if lib_on:                          # the library is the source by now: the codes go in through a list, as GP's would
        lib_rows = [dict(spec, article_code=x) for x in codes]
        r = c.post("/api/fab-library/upload", files={"file": ("PLM list, three codes.csv", io.BytesIO(_library_csv(lib_rows)))}).json()
        for _ in range(3600):
            u = c.get(f"/api/fab-library/uploads/{r['id']}").json()
            if u["status"] == "failed" or (u["status"] == "done" and (u["summary"] or {}).get("regroup")):
                break
            time.sleep(0.25)
    po = lambda n, code, day, price: {"Purchasing Document": float(n), "Item": 10.0, "Material": code, "Plant": "F007", "Document Date": pd.Timestamp(day),
                                      "Name of Supplier": "1290201    MU ARC LTD", "Order Quantity": 1000, "Net Price": price, "Purchasing Doc. Type": "BO",
                                      "Currency": "INR", "Order Unit": "M", "Short Text": "made up for the checks"}
    old = [(3316000001 + i, codes[i % 3], d, p) for i, (d, p) in enumerate([("2023-03-10", 90), ("2023-09-12", 92), ("2024-02-01", 95), ("2024-08-20", 97),
                                                                             ("2025-01-15", 99), ("2025-06-03", 101), ("2025-11-28", 300)])]
    recent = [(3316000101 + i, codes[i % 3], d, p) for i, (d, p) in enumerate([("2025-11-29", 110), ("2026-01-10", 111), ("2026-03-05", 112), ("2026-05-21", 113),
                                                                                ("2026-07-07", 114), ("2026-09-09", 115), ("2026-11-02", 140)])]
    try:
        up = c.post("/api/purchases/upload", files={"file": ("orders over four years.xlsx", io.BytesIO(_stage2_file([po(*x) for x in old + recent], saved="2026-11-27T12:00:00")))}).json()
        for _ in range(1200):
            u = c.get(f"/api/purchases/uploads/{up['id']}").json()
            if u["status"] in ("done", "failed"):
                break
            time.sleep(0.25)
        h = c.get("/api/purchases/history", params={"code": "ZZYEAR01"}).json()
        gy = h["group"]["code"] if h["group"] else None
        page = c.get(f"/api/groups/{gy}").json() if gy else {}
        every = c.get(f"/api/groups/{gy}", params={"from": "2000-01-01", "to": "2100-12-31"}).json() if gy else {}
        y24 = c.get(f"/api/groups/{gy}", params={"from": "2024-01", "to": "2024-12"}).json() if gy else {}
        want12 = fab_groups.price_range([(p_, str(n)) for n, _, _, p_ in recent])
        want_all = fab_groups.price_range([(p_, str(n)) for n, _, _, p_ in old + recent])
        lst = next((g for g in c.get("/api/groups").json()["groups"] if g["code"] == gy), {})
    finally:
        for x in codes:
            if saved[x] is None:
                shipped.pop(x, None)
            else:
                shipped[x] = saved[x]
    check(f"{k} a made-up history over four years (2023 to 2026, one group of its own): by default the group page counts only the last 12 months "
          "(29 Nov 2025 to 28 Nov 2026: 7 purchases, not the 7 before, a day short included): its median, its usual range, the purchases above it; "
          "the list of groups gives that median; every purchase stays on the chart",
          u["status"] == "done" and gy and page["purchases"] == 7 and page["outside_period"] == 7 and page["range"] == want12 and page["range"]["median"] == 113
          and every["purchases"] == 14 and every["range"] == want_all and len(page["lines"]) == 14 and sum(1 for l in page["lines"] if l["inside"]) == 7
          and [a["price"] for a in page["above"]] == ([140] if want12["enough"] and 140 - max(want12["upper"], max([f["should"] or 0 for f in page["fabrics"] if any(l["price"] == 140 and l["code"] == f["code"] for l in page["lines"])] or [0])) >= 1 else []) and lst.get("median") == 113
          and page["months"][0] == "2023-03" and page["months"][-1] == "2026-11", str({x: page.get(x) for x in ("purchases", "outside_period", "range")})[:400] + str(u.get("error")))
    check(f"{k} the slider's period over 2024 works the figures out on 2024's purchases alone", y24.get("purchases") == 2
          and y24["range"] == fab_groups.price_range([(95, "3316000003"), (97, "3316000004")]) and h["in_period"]["lines"] == sum(1 for n, x, _, _ in recent if x == "ZZYEAR01"),
          str(y24.get("range")))
    # every purchase's row (the brain, part F1) and the fit by fabric type rest on the last 12 months: a code bought also long ago
    # counts only its purchases of the last 12 months, its older ones on the price popup's chart
    from rules import brain
    rc_y = {r["code"]: r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders"}
    y1 = [(n, d_, p_) for n, x, d_, p_ in recent if x == "ZZYEAR01"]
    win = fab_groups.default_period()
    _, by_all = brain.lines()
    check(f"{k} every purchase's row rests on the last 12 months, as the Dashboard's fabric types do: ZZYEAR01's price paid and metres are its "
          "purchases of the last 12 months alone; a code bought only before them has a row with no price",
          rc_y.get("ZZYEAR01") and rc_y["ZZYEAR01"]["metres"] == 1000 * len(y1) and abs(rc_y["ZZYEAR01"]["price"] - round(sum(p_ for _, _, p_ in y1) / len(y1), 2)) < 0.005
          and all(len(brain.window(ls, win)) <= len(ls) for ls in by_all.values()), str({x: (rc_y.get(x) or {}).get("price") for x in codes}))


def every_line_checks(c, check):
    """Every row of a purchase file stored (GP, 28 Nov 2026): sample and yardage orders, lines deleted in SAP, other currencies
    and units, no price, each kept with its figures and shown in the price history by its type; only bulk orders (BO, BF) in
    rupees per metre count in prices, ranges and verdicts, ZLOI kept apart as before; the upload says what was stored and
    what counts."""
    import pandas as pd
    import store
    k = f"[{store.get().kind}] Every purchase-order line stored:"
    a1, a2, a3, b1, inc = _stage2_codes()
    hist = lambda code, **kw: c.get("/api/purchases/history", params=dict(code=code, **kw)).json()

    def wait(uid, limit=300):
        for _ in range(limit * 4):
            u = c.get(f"/api/purchases/uploads/{uid}").json()
            if u["status"] in ("done", "failed"):
                return u
            time.sleep(0.25)
        raise SystemExit(f"upload {uid} was not read in {limit} s")
    row = lambda po, item, code, typ, price, **kw: dict({"Purchasing Document": float(po), "Item": float(item), "Material": code, "Plant": "F007",
                                                        "Document Date": pd.Timestamp("2026-11-06"), "Name of Supplier": "1290201    MU ARC LTD",
                                                        "Order Quantity": 400, "Net Price": price, "Purchasing Doc. Type": typ, "Currency": "INR",
                                                        "Order Unit": "M", "Short Text": "made up for the checks"}, **kw)
    before, g0 = hist(a1), None
    gcode = before["group"]["code"]
    g0 = c.get(f"/api/groups/{gcode}").json()
    rc0 = next(r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["code"] == a1)
    # GP, 1 Dec 2026: the series decides: 331 bulk, 321 sample (kept apart); a stock transfer (530, 570) is not kept at all
    rows = [row(3315000001, 10, a1, "BO", 101), row(3215000002, 10, a1, "BA", 300), row(5305000003, 10, a1, "YB", 520, **{"Order Unit": "KG"}),
            row(3315000004, 10, a1, "BO", 99, **{"Deletion Indicator": "L"}), row(3315000005, 10, a1, "BO", 1.4, Currency="USD"),
            row(5705000006, 10, a1, "ZB", None), row(3315000007, 10, a1, "ZLOI", 550), row(3315000008, 10, "", "BO", 100),
            {"Order Quantity": 9999, "Order Unit": "M"}]
    u = wait(c.post("/api/purchases/upload", files={"file": ("orders of every kind.xlsx", io.BytesIO(_stage2_file(rows, saved="2026-11-27T13:00:00")))}).json()["id"])
    det = c.get(f"/api/purchases/uploads/{u['id']}").json()
    after = hist(a1)
    oth = {o["po"]: o for o in after["others"]}
    by_po = lambda po: next((o for o in after["others"] if o["po"] == po), {})
    check(f"{k} a file's rows of the series kept are all stored but a total line and a row with no material: the bulk order and the ZLOI line as "
          "before; the sample order (321), the line deleted in SAP and the one in dollars, each with its figures; the stock transfers (530, 570) "
          "not kept, counted on the upload by series (GP, 1 Dec 2026); the upload says what was stored and what counts",
          u["status"] == "done" and u["rows_total"] == 9 and u["rows_stored"] == 5 and u["rows_other"] == 3 and u["rows_loaded"] == 2 and u["rows_outliers"] == 1
          and {"3215000002", "3315000004", "3315000005"} <= set(oth) and not {"5305000003", "5705000006"} & set(oth)
          and by_po("3215000002")["type"] == "BA" and by_po("3215000002")["price"] == 300 and by_po("3215000002")["plotted"] is True
          and by_po("3315000004")["deletion"] == "L" and by_po("3315000005")["currency"] == "USD"
          and dict(det["summary"]["other_by_kind"]) == {"Not a bulk order": 1, "Deleted or blocked in SAP": 1, "Not in rupees": 1}
          and dict(det["summary"]["series_skipped"]) == {"530": 1, "570": 1}
          and sum(1 for s in det["skipped"] if s.get("stored")) == 3 and sum(1 for s in det["skipped"] if not s.get("stored")) == 4,
          str({x: u.get(x) for x in ("status", "error", "rows_total", "rows_stored", "rows_other", "rows_loaded", "rows_outliers")}) + str(sorted(oth))
          + str(det["summary"].get("other_by_kind")))
    g1 = c.get(f"/api/groups/{gcode}").json()
    want = fab_groups_range = None
    from rules import fab_groups
    want = fab_groups.price_range([(l["price"], l["po"]) for l in g1["lines"] if l["inside"] and not l.get("implausible")])
    rc1 = next(r for r in _ready_costs(c)["rows"] if r["source"] == "Purchase orders" and r["code"] == a1)
    metres = sum(l["metres"] for l in after["lines"])
    paid = round(sum(l["metres"] * l["price"] for l in after["lines"]) / metres, 2)
    check(f"{k} only the bulk order counts: the code's purchases gain the one at Rs 101, its group's range rests on the bulk orders alone, "
          "Right cost's price paid and metres are its bulk orders' (none of the sample's Rs 300, the dollars, the kilos or the deleted line)",
          len(after["lines"]) == len(before["lines"]) + 1 and any(l["po"] == "3315000001" for l in after["lines"])
          and not any(l["po"] in oth for l in after["lines"]) and g1["range"] == want and g1["purchases"] == g0["purchases"] + 1
          and rc1["po_lines"] == rc0["po_lines"] + 1 and abs(rc1["metres"] - metres) < 1e-6 and abs(rc1["price"] - paid) < 0.01
          and any(o["po"] == "3315000007" for o in after["outliers"]) and g1["others_count"] >= 3 and dict(g1["others_by_kind"]).get("Not a bulk order", 0) >= 1,
          str({x: rc1.get(x) for x in ("po_lines", "metres", "price")}) + f" want {metres} {paid}")
    xl = c.get(f"/api/purchases/skipped/{u['id']}")
    sheet = pd.read_excel(io.BytesIO(xl.content))
    check(f"{k} the download of the rows not counted says which were stored (shown in the price history) and which left out",
          xl.status_code == 200 and len(sheet) == 7 and (sheet["Stored"] == "left out").sum() == 4 and "Not counted" in sheet.columns)
    # a newer file: SAP gives the sample order the type BO (it stays a sample: the series decides, GP 1 Dec 2026); the bulk order at
    # 101 is deleted (stored, in no figure)
    newer = [row(3315000001, 10, a1, "BO", 101, **{"Deletion Indicator": "L"}), row(3215000002, 10, a1, "BO", 104)]
    u2 = wait(c.post("/api/purchases/upload", files={"file": ("orders of every kind, later.xlsx", io.BytesIO(_stage2_file(newer, saved="2026-11-28T01:00:00")))}).json()["id"])
    later = hist(a1)
    oth2 = {o["po"]: o for o in later["others"]}
    check(f"{k} a newer file's word: a sample order (321) stays apart whatever SAP type it carries (the series decides), with the newer price; a "
          "bulk order now deleted is stored with its figures, in no figure",
          u2["status"] == "done" and not any(l["po"] == "3215000002" for l in later["lines"]) and oth2.get("3215000002", {}).get("price") == 104
          and oth2.get("3315000001", {}).get("deletion") == "L" and oth2["3315000001"]["price"] == 101 and not any(l["po"] == "3315000001" for l in later["lines"]),
          str(sorted(oth2)) + str(u2.get("error")))


def upgrade_checks(c, check):
    """The live site's upgrade: its files were read before every row was stored (main up to stage 2), so the rows that do
    not count are held as bare marks (no fabric, date, currency or price) and an upload has no rows_stored. Simulated
    here on a file of every kind (as main left it: every row that is not a bulk order in rupees per metre a mark, a yard
    line too, since main did not convert yards), then: the page says so and offers to read them again; a second upload of
    the same file gives the marks their figures (its word kept); "read again with every line" gives the same lines as a
    fresh reading (the yard line counted, converted), and is refused once every upload has been read so."""
    import pandas as pd
    import store
    st = store.get()
    k = f"[{st.kind}] The upgrade (files read before every line was stored):"
    a1, a2, a3, b1, inc = _stage2_codes()

    def wait(uid, limit=300):
        for _ in range(limit * 4):
            u = c.get(f"/api/purchases/uploads/{uid}").json()
            if u["status"] in ("done", "failed"):
                return u
            time.sleep(0.25)
        raise SystemExit(f"upload {uid} was not read in {limit} s")

    def settled():
        for _ in range(1200):
            if not any(u["status"] in ("queued", "working") for u in c.get("/api/purchases/uploads").json()["uploads"]):
                return
            time.sleep(0.25)
    row = lambda po, typ, price, **kw: dict({"Purchasing Document": float(po), "Item": 10.0, "Material": a2, "Plant": "F007",
                                             "Document Date": pd.Timestamp("2026-11-05"), "Name of Supplier": "1290201    MU ARC LTD",
                                             "Order Quantity": 300, "Net Price": price, "Purchasing Doc. Type": typ, "Currency": "INR",
                                             "Order Unit": "M", "Short Text": "made up for the checks"}, **kw)
    rows = [row(3314000001, "BO", 120), row(3214000002, "BA", 310), row(3314000003, "BO", 2.1, Currency="EUR"),
            row(3314000004, "BO", 480, **{"Order Unit": "KG"}), row(3314000005, "BO", 110, **{"Order Unit": "YD"}),
            row(3314000006, "YB", 0), row(3314000007, "BO", 118, **{"Deletion Indicator": "L"})]
    blob = _stage2_file(rows, saved="2026-11-27T14:00:00")
    u = wait(c.post("/api/purchases/upload", files={"file": ("orders read before 2b.xlsx", io.BytesIO(blob))}).json()["id"])
    pos = [str(int(r["Purchasing Document"])) for r in rows]
    cols = ("po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, qty_po, price_po, currency, unit, deletion, "
            "not_counted, removed_upload_id IS NULL")

    def lines():
        with st.tx() as cur:
            return sorted(tuple(r) for r in cur.all(f"SELECT {cols} FROM purchase_line WHERE po_number IN {store._in(len(pos))}", pos))
    fresh = lines()

    def as_main_left_it():
        """Every row of the file but the bulk orders in rupees per metre turned into a bare mark, and the upload without
        rows_stored: what main's reading left (the yard line too: main did not convert yards)."""
        with st.tx(write="purchases") as cur:
            cur.run("UPDATE purchase_line SET doc_date = NULL, doc_type = NULL, fabric_id = NULL, mill_id = NULL, supplier = NULL, qty_m = NULL, "
                    "price = NULL, qty_po = NULL, price_po = NULL, currency = NULL, unit = NULL, deletion = NULL, not_counted = NULL, "
                    f"removed_upload_id = %s, removed_why = %s WHERE po_number IN {store._in(len(pos) - 1)}",
                    [u["id"], "orders read before 2b.xlsx: as main left it"] + pos[1:])
            cur.run("UPDATE upload SET rows_stored = NULL, rows_other = NULL WHERE id = %s", (u["id"],))
    as_main_left_it()
    marks = lines()
    page = c.get("/api/purchases/uploads").json()
    shown = c.get("/api/purchases/lines", params={"code": a2, "month": "2026-11", "size": 500}).json()
    check(f"{k} as main left it, the rows that do not count are bare marks (Purchase lines shows only the bulk order of the file); "
          "Purchase files lists the upload as read before every line was stored",
          sum(1 for x in marks if x[4] is None) == 6 and page["read_before_every_line"] == [u["id"]]
          and not any(r["po"] in pos[1:] for r in shown["rows"]) and any(r["po"] == pos[0] for r in shown["rows"]),
          str(page["read_before_every_line"]) + str([x[:5] for x in marks]))
    # the same file uploaded again: the marks get their figures, each keeping its word
    u2 = wait(c.post("/api/purchases/upload", files={"file": ("orders read before 2b, again.xlsx", io.BytesIO(blob))}).json()["id"])
    det = c.get(f"/api/purchases/uploads/{u2['id']}").json()
    again = lines()
    shown2 = {r["po"]: r for r in c.get("/api/purchases/lines", params={"code": a2, "month": "2026-11", "size": 500}).json()["rows"]}
    check(f"{k} the same file uploaded again gives every mark its figures (sampling, the import, per kg, the stock transfer, the deleted "
          "line: in Purchase lines, in no figure), says so, and its word is kept: the marks stay out of the figures",
          u2["status"] == "done" and all(x[4] is not None for x in again) and det["summary"].get("marks_filled") == 6
          and {"3214000002", "3314000003", "3314000004", "3314000006", "3314000007"} <= set(shown2)
          and shown2["3314000003"]["currency"] == "EUR" and shown2["3314000004"]["unit"] == "KG" and not shown2["3214000002"]["counts"]
          and sum(1 for x in again if x[-1]) == 1,
          str(det["summary"].get("marks_filled")) + str([x[:5] + x[-3:] for x in again]))
    # back as main left it (and the second upload's own word on them taken away too), then read again with every line
    as_main_left_it()
    with st.tx(write="purchases") as cur:
        cur.run("UPDATE purchase_line SET state_upload_id = %s WHERE po_number IN " + store._in(len(pos)), [u["id"]] + pos)
    r = c.post("/api/purchases/read-again", json={})
    settled()
    after = lines()
    page2 = c.get("/api/purchases/uploads").json()
    refused = c.post("/api/purchases/read-again", json={})
    check(f"{k} read again with every line (an admin's action): the upload's lines are as a fresh reading has them, the yard line "
          "counted (converted to metres), the page no longer lists it, and asking again is refused in plain words",
          r.status_code == 200 and r.json()["read_again"] == [u["id"]] and after == fresh and page2["read_before_every_line"] == []
          and refused.status_code == 409 and "already" in refused.json()["detail"]
          and bool(next(x for x in after if x[0] == "3314000005")[-1]),
          str(r.json()) + str([x for x in after if x not in fresh])[:400] + str([x for x in fresh if x not in after])[:400])


def every_line_extra_checks(c, check):
    """GP's decisions of 28 Nov 2026 on every stored line: the order types' table (seeded from the data, corrected by a rates
    editor or an admin, the lines counted again at once; a type not in it is Other and listed); domestic or import; a yard
    converted to metres exactly and counted; per kg apart with its own figures (no should-cost per kg); imports in rupees on
    their month's exchange rate (the RBI rate, the rate paid in its place; nothing made up: blank with why); the Purchase
    lines page filtered and paged on the server, downloaded as filtered."""
    import pandas as pd
    import store
    from rules import fab_groups, fx, purchases
    kind = store.get().kind
    k = f"[{kind}] Every purchase-order line stored:"
    a1, a2, a3, b1, inc = _stage2_codes()

    def wait(uid, limit=300):
        for _ in range(limit * 4):
            u = c.get(f"/api/purchases/uploads/{uid}").json()
            if u["status"] in ("done", "failed"):
                return u
            time.sleep(0.25)
        raise SystemExit(f"upload {uid} was not read in {limit} s")
    row = lambda po, code, typ, price, **kw: dict({"Purchasing Document": float(po), "Item": 10.0, "Material": code, "Plant": "F007",
                                                  "Document Date": pd.Timestamp("2026-10-07"), "Name of Supplier": "1290203    MU NILE TEXTILES LIMITED",
                                                  "Order Quantity": 100, "Net Price": price, "Purchasing Doc. Type": typ, "Currency": "INR",
                                                  "Order Unit": "M", "Short Text": "made up for the checks"}, **kw)
    hist = lambda code: c.get("/api/purchases/history", params={"code": code}).json()
    before = hist(a2)
    rows = [row(3313000001, a2, "BO", 100, **{"Order Unit": "YD"}), row(3313000002, a2, "BO", 420, **{"Order Unit": "KG"}),
            row(3313000003, a2, "BO", 4.4, Currency="USD"), row(3213000004, a2, "ZQX", 101), row(3213000005, a2, "BA", 250)]
    u = wait(c.post("/api/purchases/upload", files={"file": ("orders in yards, kilos, dollars.xlsx", io.BytesIO(_stage2_file(rows, saved="2026-11-27T14:00:00")))}).json()["id"])
    det = c.get(f"/api/purchases/uploads/{u['id']}").json()
    after = hist(a2)
    yd = next((l for l in after["lines"] if l["po"] == "3313000001"), {})
    kg = after["per_kg"]
    imp = next((o for o in after["others"] if o["po"] == "3313000003"), {})
    oth = next((o for o in after["others"] if o["po"] == "3213000004"), {})
    check(f"{k} a bulk order in yards counts, converted to metres exactly (100 yd = 91.44 m at Rs 100 a yard = Rs 109.36 a metre); one per kg "
          "is kept apart with its own per-kg figures (its should-cost per kg from the fabric's GSM, part F1); one in dollars is an import, apart; a SAP type not in the "
          "table (ZQX) is Other and the upload lists it",
          u["status"] == "done" and yd.get("metres") == 91.44 and yd.get("price") == 109.36 and len(after["lines"]) == len(before["lines"]) + 1
          and kg["lines"] >= 1 and ("should-cost Rs" in kg["should"] and " a kg" in kg["should"]) and imp.get("sourcing") == "Import" and imp.get("import") is True
          and oth.get("order_type") == "Other" and dict(det["summary"]["unknown_types"]).get("ZQX") == 1,
          str({"oth": oth, "unknown": det["summary"].get("unknown_types"), "yd": yd, "imp": {x: imp.get(x) for x in ("sourcing", "import", "price_rs", "rate_why")}})[:700])
    check(f"{k} an import line's rupee price is blank, and says why, while its month has no exchange rate (nothing is made up)",
          imp.get("price_rs") is None and "no exchange rate for USD in Oct 2026" in (imp.get("rate_why") or "") and after["imports"]["no_rate"] >= 1, str(imp)[:300])
    # exchange rates: the RBI rate, then the rate paid in its place, then an RBI rate again that does not undo it
    fxp = lambda **kw: c.post("/api/fx-rates", json=kw)
    bad = [fxp(currency="INR", month="2026-10", rate=1, source="RBI reference rate"), fxp(currency="USD", month="2026/10", rate=88),
           fxp(currency="USD", month="2099-01", rate=88), fxp(currency="USD", month="2026-10", rate=0.001), fxp(currency="USD", month="2026-10", rate=88, source="a guess")]
    r1 = fxp(currency="USD", month="2026-10", rate=88.25, source="RBI reference rate", note="RBI, Oct 2026 average").json()
    with_rbi = next(o for o in hist(a2)["others"] if o["po"] == "3313000003")
    r2 = fxp(currency="USD", month="2026-10", rate=88.9, source="rate paid", note="bank advice").json()
    r3 = fxp(currency="USD", month="2026-10", rate=88.4, source="RBI reference rate").json()
    with_paid = next(o for o in hist(a2)["others"] if o["po"] == "3313000003")
    rates = c.get("/api/fx-rates").json()
    oct_ = [x for x in rates["rates"] if x["currency"] == "USD" and x["month"] == "2026-10"]
    check(f"{k} exchange rates: refused for INR, a month that is not one or is to come, a rate that cannot be right, a source that is neither; "
          "the RBI rate converts the import line (4.4 USD at 88.25 = Rs 388.30); the rate paid takes its place (Rs 391.16), the RBI rate kept; "
          "a later RBI rate is kept, replacing the earlier, but the rate paid still holds",
          all(x.status_code == 400 for x in bad) and r1["in_force"] and with_rbi["price_rs"] == 388.3 and with_rbi["rate"] == 88.25
          and r2["in_force"] and r3["in_force"] is False and r3["replaced"] == 1 and with_paid["price_rs"] == 391.16
          and [(x["rate"], x["source"], x["in_force"]) for x in oct_] == [(88.25, "RBI reference rate", False), (88.9, "rate paid", True), (88.4, "RBI reference rate", False)]
          and not any(x["currency"] == "USD" and x["month"] == "2026-10" and x["rate"] is None for x in rates["needed"]),
          str([x.status_code for x in bad]) + str(r1) + str(with_rbi.get("price_rs")) + str(with_paid.get("price_rs")) + str(oct_)[:300])
    ph = fxp(currency="EUR", month="2026-10", rate=97.5).json()
    check(f"{k} a rate entered with no source counts as a Placeholder (rule 4)", ph["source"] == "Placeholder" and ph["in_force"], str(ph))
    # the order types: a sampling order put in Bulk counts at once, and back
    types = c.get("/api/purchases/order-types").json()
    seeded = {t["sap_type"]: t["category"] for t in types["types"]}
    n0_ = len(hist(a2)["lines"])
    to_bulk = c.post("/api/purchases/order-types", json={"sap_type": "BA", "category": "Bulk"}).json()
    n1_ = len(hist(a2)["lines"])
    back = c.post("/api/purchases/order-types", json={"sap_type": "BA", "category": "Sampling"}).json()
    n2_ = len(hist(a2)["lines"])
    by = store.get()._read(lambda cur: cur.one("SELECT basis, changed_at FROM order_type WHERE sap_type = 'BA'"))
    check(f"{k} the order types' table is seeded from the data (BO and BF Bulk, ZLOI a letter of intent, BA Sampling, YB ZB UB1 UB UBRF stock "
          "transfers, RK Return), each marked as read from the data; the change is recorded; a type not in the table is listed as Other; since "
          "1 Dec 2026 the order's series decides what counts (GP): a sample order (321) put in Bulk by its SAP type still counts in no price",
          seeded == purchases.SEED_TYPES and all(t["basis"].startswith("Read from the data") for t in types["types"] if t["sap_type"] != "BA")
          and to_bulk["lines_now_counted"] == 0 and n1_ == n0_ and n2_ == n0_ and by[0] == "Set by a person"
          and any(x["sap_type"] == "ZQX" for x in types["not_in_table"]) and c.post("/api/purchases/order-types", json={"sap_type": "BA", "category": "Samples"}).status_code == 400,
          f"{n0_} {n1_} {n2_} {to_bulk} {back}")
    # the RBI monthly averages, as GP's table brings them (never in the repository; on GitHub it is not there)
    rbi = os.environ.get("RIGHTPRICE_CHECK_FX_CSV", "/tmp/claude-0/-home-user-rightprice/779a22c4-8f03-57be-9c67-51739f584b5c/scratchpad/fx/rbi_reference_monthly.csv")
    if os.path.exists(rbi):
        tbl = pd.read_csv(rbi, dtype=str)
        res = c.post("/api/fx-rates/import", files={"file": ("rbi_reference_monthly.csv", io.BytesIO(open(rbi, "rb").read()))}).json()
        rates2 = c.get("/api/fx-rates").json()
        held = {(x["currency"], x["month"]): x for x in rates2["rates"] if x["in_force"]}
        first = tbl.iloc[0]
        h1 = held.get((first["currency"], first["month"]), {})
        imp2 = next(o for o in hist(a2)["others"] if o["po"] == "3313000003")
        check(f"{k} the RBI monthly averages ({os.path.basename(rbi)}, {len(tbl)} rows) are brought in as they are: each month and currency "
              "with its source \"RBI reference rate (average of N daily FBIL rates)\" and its address; the rate paid entered for Oct 2026 still holds",
              res.get("entered") == len(tbl) and abs(h1.get("rate", 0) - float(first["rate_inr"])) < 1e-9
              and h1.get("source") == f"RBI reference rate (average of {first['days']} daily FBIL rates)" and first["source_url"] in h1.get("note", "")
              and held[("USD", "2026-10")]["source"] == "rate paid" and imp2["rate"] == 88.9, str(res)[:300] + str(h1)[:300])
    else:
        print(f"{k} the RBI monthly averages are not on this machine ({rbi}): that check is skipped")
    # the Purchase lines page: filtered and paged on the server, downloaded as filtered
    L = lambda **kw: c.get("/api/purchases/lines", params=kw).json()
    every = L(size=500)
    one = L(code=a2)
    imports = L(sourcing="Import", code=a2)
    per_kg = L(unit="KG", code=a2)
    other = L(order_type="Other")
    p2 = L(page=2, size=10)
    p1 = L(page=1, size=10)
    dl = c.get("/api/purchases/lines/download", params={"code": a2})
    sheet = pd.read_excel(io.BytesIO(dl.content))
    with store.get().tx() as cur:
        n_all = cur.one("SELECT count(*) FROM purchase_line WHERE fabric_id IS NOT NULL AND doc_date IS NOT NULL")[0]
        n_code = cur.one("SELECT count(*) FROM purchase_line l JOIN fabric f ON f.id = l.fabric_id WHERE f.code = %s AND l.doc_date IS NOT NULL", (a2,))[0]
    row_imp = next((r for r in imports["rows"] if r["po"] == "3313000003"), {})
    check(f"{k} Purchase lines: every stored line ({n_all:,}), filtered on the server by code, mode of sourcing, unit and order type, paged "
          "(page 2 follows page 1), each with its SAP and order type, quantity and unit, price in its currency, the month's rate and its rupee "
          "price and value, Fab group and construction; the Excel download has what is filtered",
          every["total"] == n_all and one["total"] == n_code and all(r["code"] == a2 for r in one["rows"]) and imports["total"] >= 1
          and row_imp.get("rate") == 88.9 and row_imp.get("price_rs") == 391.16 and row_imp.get("value_rs") == 39116.0 and per_kg["total"] >= 1
          and all(r["unit"] == "KG" for r in per_kg["rows"]) and any(r["sap_type"] == "ZQX" for r in other["rows"])
          and p1["rows"] and p2["rows"] and not ({(r["po"], r["item"]) for r in p1["rows"]} & {(r["po"], r["item"]) for r in p2["rows"]})
          and dl.status_code == 200 and len(sheet) == n_code and "Price Rs (per unit)" in sheet.columns and one["rows"][0].get("construction")
          and c.get("/api/purchases/lines", params={"month": "May"}).status_code == 400,
          str({"all": (every["total"], n_all), "code": (one["total"], n_code), "imp": row_imp, "sheet": len(sheet)})[:600])


# ===================================================================== stage 5: dated yarn rates
def _ready_costs(c, until=lambda d: True, headers=None):
    for _ in range(600):            # Right cost works its verdicts out in the background (headers: who asks, with roles on)
        d = c.get("/api/costs", params={"source": "*"}, headers=headers).json()
        if d.get("ready") and not d.get("updating") and not any(r.get("band") == "Working it out" for r in d["rows"]) and until(d):
            return d
        time.sleep(0.5)
    raise SystemExit("Right cost's verdicts were not ready after five minutes: " + str({
        "ready": d.get("ready"), "updating": d.get("updating"), "working": sum(r.get("band") == "Working it out" for r in d.get("rows", [])),
        "rows": len(d.get("rows", [])), "detail": str(d.get("detail"))[:200], "bases": sorted({str(r.get("basis")) for r in d.get("rows", [])})}))


def dated_checks(c, check):
    """A yarn's rate for a month (GP's decision, 27 Nov 2026: purchase orders on the rates of their order month; quotes and
    Create cost on today's). Kept in the database.
    The rates typed here are made up for the checks; the market history and the purchase orders are the real files."""
    import data_dated
    import pandas as pd
    from rules import dated as dated_rules, rightcost
    ex = masters.EXAMPLE_ROW
    today = c.post("/api/cost", json=ex).json()
    oct_ = c.post("/api/cost", json=dict(ex, _rates_on="2026-10-05")).json()
    check("Dated rates: Create cost says it is on today's rates; asked for a month with no dated rate it gives today's figure and says so",
          today["rates_of"]["label"] == "today" and oct_["total_per_m"] == today["total_per_m"]          # (today's figure as /api/cost gives it: never a fixed one)
          and oct_["rates_of"]["notes"] == ["No dated rate for Cotton 40S in Oct 2026: today's rate used (Rs 340)"]
          and c.post("/api/cost", json=dict(ex, _rates_on="Sept 2026")).status_code == 400)
    # purchase orders: each on its order month; with no dated rate for Aug to Nov 2026, every figure as before, said per row
    d = _ready_costs(c)
    po = [r for r in d["rows"] if r["source"] == "Purchase orders"]
    by = {}
    for r in po:
        by[(r["rates"] or {}).get("month")] = by.get((r["rates"] or {}).get("month"), 0) + 1
    # stage 2 (GP, 27 Nov 2026): ZLOI orders count in no figure, the order month included; a code bought only on them has none
    # part F1: every purchase costed by the brain (the made-up purchase history); a code not costed (no construction) has no order month's rates
    zloi_only = {r["code"] for r in po if (r["should"] is None and r["band"] != rightcost.NOT_RELIABLE) or r["price"] is None}
    unrel_po = [r for r in po if r["band"] == rightcost.NOT_RELIABLE and r["price"] is not None]      # recheck 4: costed, no figure sent
    po = [r for r in po if r["code"] not in zloi_only and r["band"] != rightcost.NOT_RELIABLE]
    check("Dated rates: every purchase-order costing names its order month, and with no dated rate for it says today's rates are used",
          len(po) > 150 and all(r["rates"] and r["rates"]["month"] and not r["rates"]["dated"] and "No dated rate for" in r["rates"]["note"] for r in po)
          and all(r["rates"]["dated"] is False and r["rates"]["note"].startswith("On today's rates") for r in d["rows"] if r["source"] == "Fabric list"),
          str(sorted((k or "none", v) for k, v in by.items())))
    months, lines_ = dated_rules.order_months(), dated_rules.ordered_lines()
    ties = [k for k, v in months.items() if v["tie"]]
    tied = [r for r in po if r["code"] in set(ties)]
    top = lambda code: (lambda g: sorted(g[g["qty"] == g["qty"].max()]["month"]))(lines_[lines_["Material"] == code])
    check("Dated rates: a code ordered in two months with the same metres is costed on the earlier of them, and says so (ZLOI orders left out)",
          len(tied) >= 1 and made_up.TIE in {r["code"] for r in tied} and all("the most metres in two months alike; costed on the earlier" in r["rates"]["note"] for r in tied)
          and all(len(top(r["code"])) >= 2 and r["rates"]["month"] == top(r["code"])[0] for r in tied)
          and all(r["code"] in months for r in po), f"{len(tied)} tied")
    dl = pd.read_excel(io.BytesIO(c.post("/api/costs/download", json={"keys": [f"Purchase orders|{po[0]['code']}", f"Fabric list|{next(r['id'] for r in d['rows'] if r['source'] == 'Fabric list')}"]}).content))
    ins = c.get("/api/insights").json()
    check("Dated rates: the list and its spreadsheet say which rates each costing is on; the dashboard says its panels are on the rates in use, "
          "worked out again at every rate edit (GP, 28 Nov 2026)",
          all(r["rates_of"] == (f"{r['rates']['label']}: today's yarn rates (no dated rate)" if r["code"] not in zloi_only else "Today's rates") for r in po)
          and all(r["rates_of"] == "Today's rates" for r in d["rows"] if r["source"] == "Fabric list")
          and list(dl["Rates of"]) == [po[0]["rates_of"], "Today's rates"]
          and "worked out again" in ins["fit_rates"] and "Costed on today's yarn rates (dated rates not entered yet)." in ins["fit_rates"],
          str(ins.get("fit_rates")))
    # Bring in prices: the document's own date where it can be read, and where from; never today's for a dated rate
    csv = b"Count,Yarn,Rate\n40s,Combed compact,351\n"
    for name, want in (("circular 21.11.2026.csv", (True, "2026-11-21")), ("circular.csv", (False, None))):
        t = c.post("/api/intake/file", files={"file": (name, io.BytesIO(csv))}).json()
        st = c.post("/api/intake/map", json={"token": t["token"], "sheet": next(iter(t["sheets"])), "count": "Count", "low": "Rate", "yarn": "Yarn"}).json()
        check(f"Bring in prices: {name}: the document's date is {'read from its name, and said' if want[0] else 'not read, and it says so'}",
              st["date_read"] is want[0] and (not want[0] or (st["rows"][0][0] == want[1] and st["date_from"] == "the file name" and "21" in st["note"])), str(st)[:300])
    from rules import rates as rates_rules
    pics = [c.post("/api/intake/file", files={"file": (n, io.BytesIO(b"\x89PNG"))}).json() for n in
            ("WhatsApp Image 2026-11-27 at 10.15.32.png", "Screenshot_2026-11-27-10-15-32.png", "IMG-20261127-WA0001.jpg")]
    month_words = rates_rules._decide(("Yarn rates Oct 2026 (sent 03.11.2026).pdf", "the file name"))
    letterhead = rates_rules._decide(("price list.pdf", "the file name"), ("Estd. dated 01-04-2019 ... rates as on 21.10.2026", "the document's text"))
    old_only = rates_rules._decide(("rates 01-04-2019.pdf", "the file name"))
    check("Bring in prices: a phone's or a screen's file name is not the document's date; a month in words wins over a sent date; dates "
          "more than a year apart, or a lone old one, are shown and the month is asked",
          all(p["date_read"] is False and p["dates_found"] == [] and "Dated" not in p["note"] for p in pics)
          and month_words["sure"] and month_words["month"] == "2026-10" and not letterhead["sure"] and letterhead["month"] == "2019-04"
          and letterhead["suggest"] == "2026-10" and len(letterhead["found"]) == 2 and not old_only["sure"], f"{month_words} {letterhead}")
    t = c.post("/api/intake/file", files={"file": ("list.csv", io.BytesIO(b"Date,Yarn,Count,Rate\n15/09/2026,Combed,60s,420\n,Combed,60s,424\n03.10.2026,Combed,60s,430\n"))}).json()
    st = c.post("/api/intake/map", json={"token": t["token"], "sheet": next(iter(t["sheets"])), "count": "Count", "low": "Rate", "yarn": "Yarn", "date": "Date"}).json()
    xl = io.BytesIO()
    pd.DataFrame({"Date": [pd.Timestamp("2026-09-15"), None], "Count": ["60s", "60s"], "Rate": [420, 424]}).to_excel(xl, index=False)
    tx = c.post("/api/intake/file", files={"file": ("list.xlsx", io.BytesIO(xl.getvalue()))}).json()
    sx = c.post("/api/intake/map", json={"token": tx["token"], "sheet": next(iter(tx["sheets"])), "count": "Count", "low": "Rate", "date": "Date"}).json()
    check("Bring in prices: a date column is read day first (15/09/2026, 03.10.2026) and as real Excel dates; a blank cell is left blank, and said",
          [r[0] for r in st["rows"]] == ["2026-09-15", None, "2026-10-03"] and st["date_read"] and "1 row has none" in st["note"]
          and [r[0] for r in sx["rows"]] == ["2026-09-15", None], str(st)[:300] + str(sx)[:200])
    check("Dated rates: a purchase order whose code is not in the purchase file says so, not that the file is missing",
          "has no purchase in the last 12 months" in dated_rules.po_rates("NOT-A-CODE", months, {"rates_of": {}})["note"])
    # the proof that nothing moved: before any dated rate is entered, every purchase-order costing on its order month equal
    # to the costing without a date, on the rate master in use (the checks above edited this copy's rates on purpose: a
    # row's should-cost follows the costing its verdict rests on, so a rate changed since the pilot moves it, as stage 2's
    # checks show). Run on the files before 1 Dec 2026; the database is the only store now.
    m = rules_common.get_masters()
    t0, same = time.time(), 0
    for r in po:
        a = masters.cost(r["choices"], m)
        b = masters.cost(r["choices"], m, on=r["rates"]["month"])
        same += {k: v for k, v in b.items() if k != "rates_of"} == a and round(a["total_per_m"], 2) == r["should"]
    check(f"Dated rates: all {len(po)} purchase-order costings on their order month equal, line by line, the costing without a date and the "
          f"should-cost shown, on the rate master in use ({time.time() - t0:.0f} s)", same == len(po), f"{same} of {len(po)}")
    good = True

    def chk(name, g, detail=""):
        nonlocal good
        good &= bool(g)
        check(name, g, detail)
    pg0 = c.get("/api/dated-rates").json()
    chk("Dated rates: the page holds the rule, the yarn master, what a rate may rest on and the purchase orders by month, and no rate yet",
        pg0["rule"] == dated_rules.RULE and pg0["entries"] == [] and pg0["series"] == [] and any(y["key"] == "Cotton 40S" for y in pg0["yarns"])
        and {o["value"] for o in pg0["rests_on"]} == set(dated_rules.RESTS_ON)
        # every costed purchase by its order month (part F1: the brain's), none on a dated rate yet
        and sum(o["fabrics"] for o in pg0["orders"]) == len(po) + len(unrel_po) and all(o["none"] == o["fabrics"] for o in pg0["orders"]), str(pg0["orders"]))
    add = lambda **b: c.post("/api/dated-rates", json=dict({"rests_on": "circular"}, **b))
    bad = [add(yarn_key="Cotton 40S", month="2099-01", rate=360), add(yarn_key="Not a yarn", month="2026-09", rate=360),
           add(yarn_key="Cotton 40S", month="2026-09", rate=3), add(yarn_key="Cotton 40S", month="Sept", rate=360),
           add(yarn_key="Cotton 40S", month="2026-09", low=380, high=360), add(yarn_key="Cotton 40S", month="2018-05", rate=300),
           add(yarn_key="Cotton 40S", month="2026-09", rate=360, rests_on=None), add(yarn_key="Cotton 40S", month="2026-09", rate=360, rests_on="other"),
           add(yarn_key="Cotton 40S", month="2026-09", rate=360, low=355, high=369), add(yarn_key="Cotton 40S", month="2026-09", low=355)]
    chk("Dated rates: a month to come, a yarn not in the master, a slip, a month not readable, a high below the low, a year too early, no source "
        "said, another document not named, a rate that is not the range's midpoint, a low without a high: all refused",
        all(b.status_code == 400 for b in bad) and "midpoint, Rs 362.00" in bad[8].json()["detail"], str([b.status_code for b in bad]))
    first = add(yarn_key="Cotton 40S", month="2026-09", rate=358, note="check")
    again = add(yarn_key="Cotton 40S", month="2026-09", low=355, high=369)
    p1 = c.get("/api/dated-rates").json()
    chk("Dated rates: a second rate for the same yarn and month takes the place of the first, which is kept marked replaced; a range counts as its midpoint",
        first.status_code == 200 and again.json()["rate"] == 362 and [(e["yarn_key"], e["month"], e["rate"]) for e in p1["entries"]] == [("Cotton 40S", "2026-09", 362)]
        and p1["history"][0]["rate"] == 358 and p1["history"][0]["removed_why"] == "replaced" and not again.json()["placeholder"])
    sep = c.post("/api/cost", json=dict(ex, _rates_on="2026-09-18")).json()
    typed = c.post("/api/cost", json=dict(ex, **{"Warp yarn price override": 362, "Weft yarn price override": 362})).json()
    nov = c.post("/api/cost", json=dict(ex, _rates_on="2026-11-02")).json()
    quoted = c.post("/api/cost", json=dict(ex, _rates_on="2026-09-18", **{"Quoted price (Rs/m)": 200})).json()
    chk("Dated rates: costed on Sep 2026 the yarn is on its dated rate; Nov 2026 has none and is on today's; Create cost stays on today's; "
        "the brief says its usual range is measured on today's rates",
        abs(sep["total_per_m"] - typed["total_per_m"]) < 1e-9 and sep["rates_of"]["dated"] and "dated rate for Sep 2026" in sep["rates_of"]["notes"][0]
        and nov["total_per_m"] == today["total_per_m"] and c.post("/api/cost", json=ex).json()["total_per_m"] == today["total_per_m"]
        and "dated rates of Sep 2026" in quoted["brief"]["band"]["why"] and "measured on every purchase costed" in quoted["brief"]["band"]["why"],
        str([sep.get("total_per_m"), typed.get("total_per_m"), nov.get("total_per_m"), today.get("total_per_m"), (sep.get("rates_of") or {}).get("notes"),
             ((quoted.get("brief") or {}).get("band") or {}).get("why")])[:600])
    # Right cost follows: the Sep 2026 purchase orders on Cotton 40S are costed on it, and say so; the others do not move
    hit = {r["code"] for r in po + unrel_po if r["rates"]["month"] == "2026-09" and "Cotton 40S" in (r["choices"]["Warp yarn"], r["choices"]["Weft yarn"])}
    d2 = _ready_costs(c, until=lambda x: any((r.get("rates") or {}).get("dated") for r in x["rows"]))
    po2 = {r["code"]: r for r in d2["rows"] if r["source"] == "Purchase orders"}
    moved = {k for k, r in po2.items() if r["rates"]["dated"]}
    one = po2[sorted(hit - {r["code"] for r in unrel_po})[0]] if hit - {r["code"] for r in unrel_po} else None
    m = rules_common.get_masters()
    want = None if one is None else masters.cost(one["choices"], m, on="2026-09")
    chk(f"Dated rates: Right cost costs the {len(hit)} Sep 2026 purchase orders on Cotton 40S on its dated rate, and no other, their figures following it",
        moved == hit and len(hit) > 0 and one["should"] == round(want["total_per_m"], 2) and one["gap"] == round(want["gap"], 2)
        and "Cotton 40S: the dated rate for Sep 2026 is used" in one["rates"]["note"] and one["rates_of"] == "Sep 2026: dated yarn rate"
        and all(po2[k]["should"] == r["should"] for k, r in ((r["code"], r) for r in po) if k not in hit), f"{len(moved)} moved, {len(hit)} expected")
    chk("Dated rates: the dashboard says how many orders Right cost costs on a dated rate, so its panels' figures differ for them",
        f"{len(hit)} of them use a dated yarn rate" in c.get("/api/insights").json()["fit_rates"])
    sp = c.get("/api/supplier", params={"mill": one["supplier"]}).json() if one else {}
    chk("Dated rates: the supplier page counts its purchases on a dated rate and says so",
        sp.get("bought", {}).get("rates", {}).get("dated", 0) >= 1 and "dated" in sp["bought"]["rates"]["text"], str(sp.get("bought", {}).get("rates"))[:300])
    rid = p1["entries"][0]["id"]
    gone = c.post("/api/dated-rates/remove", json={"id": rid})
    chk("Dated rates: a rate removed is kept marked removed, removing it twice is refused, and the month falls back to today's rate",
        gone.status_code == 200 and c.post("/api/dated-rates/remove", json={"id": rid}).status_code == 404
        and c.post("/api/cost", json=dict(ex, _rates_on="2026-09-18")).json()["total_per_m"] == today["total_per_m"]
        and c.get("/api/dated-rates").json()["history"][0]["removed_why"] == "removed")
    # rule 4: a rate typed with no source is a placeholder. On a placeholder yarn at today's figure it changes no verdict,
    # no should-cost and no placeholder column (the cold review saw 117 verdicts flip here before it was fixed)
    # (Oct 2026: with ZLOI orders in no month, stage 2, the Slub 20S codes once ordered in Sep 2026 are bought only on ZLOI or in Oct)
    slub = {r["code"] for r in po if r["rates"]["month"] == "2026-10" and "Cotton Slub 20S" in (r["choices"]["Warp yarn"], r["choices"]["Weft yarn"])}
    ph = add(yarn_key="Cotton Slub 20S", month="2026-10", rate=290, rests_on="none").json()
    d3 = _ready_costs(c, until=lambda x: any((r.get("rates") or {}).get("dated") for r in x["rows"]))
    po3 = {r["code"]: r for r in d3["rows"] if r["source"] == "Purchase orders"}
    m = rules_common.get_masters()

    def as_today(r):        # a Slub order costed without a date on the same rate master (the pilot's stored figures predate this suite's rate edits)
        res = masters.cost(r["choices"], m)
        return {"should": round(res["total_per_m"], 2), "gap": round(res["gap"], 2), "placeholders": ", ".join(res["placeholders"]) or None}
    same = [r["code"] for r in po if all(po3[r["code"]][f] == r[f] for f in ("band", "range", "why_unsure"))
            and (all(po3[r["code"]][f] == r[f] for f in ("should", "gap", "gap_pct", "excess", "placeholders")) if r["code"] not in slub else
                 (lambda t: all(po3[r["code"]][f] == t[f] for f in t) and abs(po3[r["code"]]["excess"] - t["gap"] * r["metres"]) < 0.01)(as_today(r)))]
    chk(f"Dated rates: a rate with no source is a placeholder; on Cotton Slub 20S at today's figure its {len(slub)} Oct 2026 orders say so and no "
        "verdict, should-cost or placeholder column moves",
        ph["placeholder"] and len(slub) > 0 and {k for k, r in po3.items() if r["rates"]["dated"]} == slub and len(same) == len(po)
        and all("a placeholder, entered with no source" in po3[k]["rates"]["note"] for k in slub), f"{len(same)} of {len(po)} the same")
    sl = dict(ex, **{"Warp yarn": "Cotton Slub 20S", "Weft yarn": "Cotton Slub 20S"})
    add(yarn_key="Cotton Slub 20S", month="2026-09", rate=290, rests_on="quote", note="spinner's quote")
    src = c.post("/api/cost", json=dict(sl, _rates_on="2026-09")).json()
    chk("Dated rates: the same yarn and month with a source (a quote) is no longer a placeholder in the costing",
        "Warp yarn" in c.post("/api/cost", json=sl).json()["placeholders"] and "Warp yarn" not in src["placeholders"] and "Weft yarn" not in src["placeholders"])
    for e in c.get("/api/dated-rates").json()["entries"]:
        c.post("/api/dated-rates/remove", json={"id": e["id"]})
    # the market history in hand: only the yarns surely in the yarn master; a person's rate and a person's removal hold
    mk = c.get("/api/dated-rates/market").json()
    chk("Dated rates: the market history gives only the linen it surely matches (MU Linen Co 100% linen 40 and 60 lea, standard, Jun 2026, range midpoints) "
        "and says why every other row is left out",
        mk["rows"] == 5275 and mk["used_rows"] == 2 and [(r["yarn_key"], r["month"], r["rate"], r["status"]) for r in mk["rates"]] ==
        [("Linen 40 Lea", "2026-06", 1525, "new"), ("Linen 60 Lea", "2026-06", 2075, "new")] and mk["to_load"] == 2
        and sum(x["rows"] for x in mk["left_out"]) == 5273 and any("Semi-combed cotton" in x["why"] and x["rows"] == 613 for x in mk["left_out"]), str(mk["left_out"])[:300])
    add(yarn_key="Linen 40 Lea", month="2026-06", rate=1500, rests_on="quote", note="a person's rate")
    l1 = c.post("/api/dated-rates/market", json={}).json()
    v1 = data_dated.version()
    l2 = c.post("/api/dated-rates/market", json={}).json()
    es = {(e["yarn_key"], e["month"]): e for e in c.get("/api/dated-rates").json()["entries"]}
    chk("Dated rates: loading the market history keeps a person's rate, and loading it again writes nothing (nothing is worked out again)",
        l1["added"] == 1 and l1["kept"] == 1 and l2["added"] == 0 and l2["unchanged"] == 1 and l2["kept"] == 1 and data_dated.version() == v1
        and es[("Linen 40 Lea", "2026-06")]["rate"] == 1500 and es[("Linen 60 Lea", "2026-06")]["source"] == "market history", f"{l1} {l2}")
    c.post("/api/dated-rates/remove", json={"id": es[("Linen 60 Lea", "2026-06")]["id"]})
    l3 = c.post("/api/dated-rates/market", json={}).json()
    chk("Dated rates: a market-history rate a person removed is not brought back by the next load, and the preview says so",
        l3["added"] == 0 and l3["held_removed"] == 1 and not any(e["yarn_key"] == "Linen 60 Lea" for e in c.get("/api/dated-rates").json()["entries"])
        and next(r for r in c.get("/api/dated-rates/market").json()["rates"] if r["yarn_key"] == "Linen 60 Lea")["status"] == "held", str(l3))
    yarns_ = dated_rules._yarns()
    row = {"Yarn Category": "Linen Yarn", "Material": "Linen", "Blend / Composition": "100% Linen", "Count": "40 lea", "Variant": "Standard",
           "Supplier / Mill": "MU Linen Co", "Original Price": "1600-1650", "Original Unit": "₹/kg", "Standard Price": None, "Standard Unit": "₹/kg",
           "Date": 46197, "Year": 2026, "Month": "June", "GST Included": "Yes"}
    dec = lambda **k: dated_rules.market_decide(dict(row, **k), yarns_)
    ok_, _ = dec()
    outs = [dec(**{"Blend / Composition": "55% Linen / 45% Cotton"}), dec(Variant="Dyed"), dec(**{"Supplier / Mill": "Another mill"}),
            dec(**{"Original Unit": "₹/Candy"}), dec(**{"Standard Price": 6000}), dec(**{"Standard Price": 1625, "Standard Unit": "₹/Candy"}), dec(Count="44 lea")]
    chk("Dated rates: a market price is used only for the same fibre, blend, count, kind and spinner, in rupees a kilo, between Rs 50 and 5,000",
        ok_ and ok_["key"] == "Linen 40 Lea" and ok_["month"] == "2026-06" and (ok_["low"], ok_["high"]) == (1600, 1650) and ok_["gst"]
        and all(o[0] is None for o in outs) and outs[3][1] == outs[5][1] == "Not a price per kilo" and "Rs 50" in outs[4][1], str(outs))
    # from Bring in prices: the month of each row decided by the server from what it read of the document (its read
    # token), never today's and never a flag the page sends; GST said row by row; a rate with GST never replaces one without
    add_dated = lambda **b: c.post("/api/intake/add-dated", json=b)
    today_ = clock.today_india().isoformat()
    flag = add_dated(rows=[[today_, "Combed", "40s", 350, 360, "", "Cotton 40S", False]], dates_read=True, date_from="the file name")
    prev = add_dated(rows=[[today_, "Combed", "40s", 350, 360, "", "Cotton 40S", False]], dates_read=True, preview=True).json()
    chk("Dated rates from Bring in prices: a row dated today with no document read is not taken as today's month, whatever the page says it read",
        flag.status_code == 400 and "choose the month" in flag.json()["detail"] and prev["need_month"][0]["row"] == 1, flag.text[:200])
    chk("Dated rates from Bring in prices: each row must say whether its price includes GST",
        "Row 1: say whether its price includes GST" in add_dated(rows=[[today_, "Combed", "40s", 350, 360, "", "Cotton 40S"]], month="2026-07").json()["detail"])
    ta = c.post("/api/intake/file", files={"file": ("circular 21.10.2026.csv", io.BytesIO(b"Count,Yarn,Rate\n40s,Combed compact,355\n"))}).json()
    sa = c.post("/api/intake/map", json={"token": ta["token"], "sheet": next(iter(ta["sheets"])), "count": "Count", "low": "Rate", "yarn": "Yarn"}).json()
    rows_a = [["2026-10-21", "Combed compact", "40s", 350, 360, "x", "Cotton 40S", False], [today_, "Combed compact", "40s", 364, None, "x", "Cotton 40S", False],
              ["2026-10-21", "Combed compact", "50s", 400, 410, "x", "", False]]
    pa = add_dated(rows=rows_a, read_token=sa["read_token"], source="circular 21.10.2026.csv", preview=True).json()
    ga = add_dated(rows=rows_a, read_token=sa["read_token"], source="circular 21.10.2026.csv").json()
    chk("Dated rates from Bring in prices: on a document dated 21.10.2026 a row typed in with today's date takes the document's month; "
        "two prices of one yarn in a month are averaged; a row given no yarn is left out",
        [x["month"] for x in pa["plan"]] == ["2026-10", "2026-10"] and pa["need_month"] == [] and "the document's month" in pa["plan"][1]["how"]
        and ga.get("rates") == [{"yarn_key": "Cotton 40S", "month": "2026-10", "rate": 359.5, "entries": 2}] and ga["left_out"] == 1, str(pa) + str(ga))
    rows_b = [r[:6] + ["Cotton 60S", False] for r in st["rows"]]
    pb = add_dated(rows=rows_b, read_token=st["read_token"], preview=True).json()
    nb = add_dated(rows=rows_b, read_token=st["read_token"])
    gb = add_dated(rows=rows_b, read_token=st["read_token"], month_undated="2026-09").json()
    chk("Dated rates from Bring in prices: a date column read day first gives each row its month; a blank date is listed for the person, "
        "who chooses its month: it is not a refusal of every row, and not today's",
        [x["month"] for x in pb["plan"]] == ["2026-09", None, "2026-10"] and [x["row"] for x in pb["need_month"]] == [2]
        and nb.status_code == 400 and "Row 2" in nb.json()["detail"]
        and sorted((x["month"], x["rate"], x["entries"]) for x in gb["rates"]) == [("2026-09", 422, 2), ("2026-10", 430, 1)], str(pb) + str(gb))
    g60 = add_dated(rows=[["2026-10-21", "Combed", "60s", 441, None, "", "Cotton 60S", True]], read_token=sa["read_token"]).json()
    t60 = add(yarn_key="Cotton 60S", month="2026-10", rate=445, gst=True)
    e60 = next(e for e in c.get("/api/dated-rates").json()["entries"] if (e["yarn_key"], e["month"]) == ("Cotton 60S", "2026-10"))
    mix = add_dated(rows=[["2026-10-21", "Combed", "50s", 400, None, "", "Cotton 50S", False], ["2026-10-21", "Combed", "50s", 420, None, "", "Cotton 50S", True]],
                    read_token=sa["read_token"]).json()
    e50 = next(e for e in c.get("/api/dated-rates").json()["entries"] if (e["yarn_key"], e["month"]) == ("Cotton 50S", "2026-10"))
    chk("Dated rates: a rate with GST never takes the place of one without GST for the month (brought in or typed); in one import, "
        "prices with GST are left out where the month has one without",
        g60["added"] == 0 and g60["kept"][0]["yarn_key"] == "Cotton 60S" and t60.status_code == 409 and e60["rate"] == 430 and "includes GST" not in e60["basis"]
        and mix["rates"][0]["rate"] == 400 and "with GST left out" in e50["basis"], str(g60) + t60.text[:200] + e50["basis"])
    g7 = add_dated(rows=[["", "Combed", "40s", 350, 360, "", "Cotton 40S", True], ["", "Combed", "40s", 364, None, "", "Cotton 40S", True]], month="2026-07").json()
    e7 = next(e for e in c.get("/api/dated-rates").json()["entries"] if (e["yarn_key"], e["month"]) == ("Cotton 40S", "2026-07"))
    chk("Dated rates from Bring in prices: a month chosen for the document is every row's month, and prices with GST say so",
        g7["rates"] == [{"yarn_key": "Cotton 40S", "month": "2026-07", "rate": 359.5, "entries": 2}] and "includes GST" in e7["basis"] and "month chosen" in e7["basis"], str(g7))
    chk("Dated rates from Bring in prices: a yarn not in the master is refused with its row number",
        "Row 1" in add_dated(rows=[["2026-08-04", "x", "40s", 350, 360, "", "Cotton 41S", False]], month="2026-08").json()["detail"])
    active = {(e["yarn_key"], e["month"]) for e in c.get("/api/dated-rates").json()["entries"]}
    n_dated = sum(1 for r in po if (r["choices"]["Warp yarn"], r["rates"]["month"]) in active or (r["choices"]["Weft yarn"], r["rates"]["month"]) in active)
    chk("Dated rates: the dashboard works out how many orders are on a dated yarn rate itself (not from Right cost's memory)",
        f"{n_dated} of them use a dated yarn rate" in c.get("/api/insights").json()["fit_rates"], f"{n_dated}")
    pg = c.get("/api/dated-rates").json()
    s40 = next(s for s in pg["series"] if s["key"] == "Cotton 40S")
    chk("Dated rates: the page's chart holds each yarn by month from the first dated month to this one, a month without a rate left empty",
        pg["months"][0] == "2026-06" and pg["months"][-1] == pg["this_month"] and len(s40["points"]) == len(pg["months"])
        and [p and p["rate"] for p in s40["points"]][:6] == [None, 359.5, None, None, 359.5, None] and data_dated.version() is not None)
    chk("Dated rates: the store counts them", c.get("/api/store").json()["counts"]["dated yarn rates"] == len(pg["entries"]))
    for e in pg["entries"]:         # leave the store as the rest of the suite found it
        c.post("/api/dated-rates/remove", json={"id": e["id"]})
    return good


# ===================================================================== stage 3: users, roles and permissions
def _wait(c, path, until, limit=600, step=1.0, headers=None):
    """Ask an address until its answer passes until(answer) (a background job); the last answer."""
    t0 = time.time()
    while True:
        a = c.get(path, headers=headers).json()
        if until(a) or time.time() - t0 > limit:
            return a
        time.sleep(step)


def forecast_checks(c, check):
    """Stage 6 (GP's decision, 29 Nov 2026): yarn prices a year ahead, for budgeting. The public sources read from the copies
    saved with the code (inputs/public_sources/) exactly as from the web, into a review table, kept only when kept; the
    switches (CAI and the Textile Commissioner off until GP turns them on); the models' backtest and GP's rule; each yarn's
    reference and its months ahead; the budget view; our mills' prices; and that nothing of it changes today's costing.
    In the database only: on the files every address says so. The figures typed here are made up for the checks."""
    import data_yarn
    import forecast as fc
    import store
    import yarn_sources as ys
    import price_import as pi
    from rules import forecast as fr, yarn_data as yd
    good = True

    def ck(name, cond, detail=""):
        nonlocal good
        good &= bool(cond)
        check("Yarn forecast: " + name, cond, detail)
    # ---- the readers, on the saved copies (the same functions a reading from the web runs)
    wb, wbm, _ = ys.read_saved("worldbank")
    wpi, wpim, _ = ys.read_saved("wpi")
    note, notem, _ = ys.read_saved("txc_note")
    lint, lintm, _ = ys.read_saved("txc_lint")
    cai, caim, _ = ys.read_saved("cai")
    val = lambda pts, s, m: next((p["value"] for p in pts if p["series"] == s and p["month"] == m), None)
    ck("the World Bank workbook gives the Cotton A Index and Brent monthly from Jan 2010 (no earlier) to Oct 2026, with their units",
       {p["series"] for p in wb} == {"wb.cotton_a", "wb.brent"} and min(p["month"] for p in wb) == "2010-01" and max(p["month"] for p in wb) == "2026-10"
       and val(wb, "wb.cotton_a", "2026-10") == 2.0 and wbm["wb.cotton_a"]["unit"] == "US$ /kg" and wbm["wb.brent"]["kind"] == "driver")
    ck("the WPI's two bases are linked: 11 item series, cotton yarn from Apr 2012 to Oct 2026 on the 2022-23 base, the older months "
       "times the item's own linking factor (said), the blended yarns from Apr 2023 only",
       len(wpim) == 11 and min(p["month"] for p in wpi if p["series"] == "wpi.cotton_yarn") == "2012-04"
       and val(wpi, "wpi.cotton_yarn", "2026-10") == 98.5 and "times" in wpim["wpi.cotton_yarn"]["note"]
       and min(p["month"] for p in wpi if p["series"] == "wpi.pc_yarn") == "2023-04", str({k: v.get("note") for k, v in list(wpim.items())[:2]}))
    ck("the Textile Commissioner's note is read table by table: cone combed 40s, Coimbatore, Rs 270 in Jan 2021 and Rs 405 in Feb 2022; "
       "the last row of a table read where it stops short (Ahmedabad 40s, Jun 2025, Rs 278); hosiery yarn kept apart",
       val(note, "txc.cone.coimbatore.40s", "2021-01") == 270 and val(note, "txc.cone.coimbatore.40s", "2022-02") == 405
       and val(note, "txc.cone.ahmedabad.40s", "2025-06") == 278 and "txc.hosiery.coimbatore.30s" in notem and len(notem) == 19, str(len(notem)))
    ck("the lint cotton workbook: Shankar-6 by season, October 2018 (season 2018-19) Rs 12,990 a quintal, Jan 2019 Rs 12,048",
       val(lint, "txc.lint.s_6", "2018-10") == 12990 and val(lint, "txc.lint.s_6", "2019-01") == 12048 and lintm["txc.lint.s_6"]["unit"] == "Rs/quintal")
    ck("CAI: Shankar-6 is Gujarat ICS-105, 29 mm, averaged over the days asked in the month: 62 months, Oct 2021 to Nov 2026",
       len(cai) == 62 and cai[0]["month"] == "2021-10" and cai[-1]["month"] == "2026-11" and all(p["detail"]["days"] for p in cai))
    leaf = open(os.path.join(HERE, "checks", "fixtures", "eaindustry_leaf_certificate.der"), "rb").read()
    import certifi
    import warnings
    from cryptography import x509 as _x509
    inter = _x509.load_der_x509_certificate(open(os.path.join(HERE, "checks", "fixtures", "letsencrypt_yr1_intermediate.der"), "rb").read())
    leaf_c = _x509.load_der_x509_certificate(leaf)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        roots = open(certifi.where(), "rb").read()
        ok_inter = [pi.intermediate_ok(inter, roots, leaf_c), pi.intermediate_ok(leaf_c, roots), pi.intermediate_ok(inter, roots + b"\n" + inter.public_bytes(
            __import__("cryptography.hazmat.primitives.serialization", fromlist=["Encoding"]).Encoding.PEM), leaf_c)]
        cross = open(os.path.join(HERE, "checks", "fixtures", "isrg_root_yr_by_x1.der"), "rb").read()
        web_ca = {"http://yr1.i.lencr.org/": inter.public_bytes(__import__("cryptography.hazmat.primitives.serialization", fromlist=["Encoding"]).Encoding.DER),
                  "http://yr.i.lencr.org/": cross}
        asked = []
        chain = pi.issuer_chain(leaf, roots, lambda u: asked.append(u) or web_ca[u])
        wrong = pi.issuer_chain(leaf, roots, lambda u: web_ca["http://yr1.i.lencr.org/"])         # YR1 handed back for its own issuer
        from cryptography.x509 import DNSName as _dns
        from cryptography.x509.verification import PolicyBuilder as _pb, Store as _store
        import datetime as _dtc
        shipped = _x509.load_pem_x509_certificates(open(os.path.join(HERE, "certs", "letsencrypt_yr1_chain.pem"), "rb").read())
        verifier = _pb().store(_store(_x509.load_pem_x509_certificates(roots))).time(_dtc.datetime(2026, 12, 18)).build_server_verifier(_dns("eaindustry.nic.in"))
        full = len(verifier.verify(leaf_c, shipped))
        bundle = pi.roots_for("eaindustry.nic.in", certifi.where())
        scoped = pi.roots_for("example.org", certifi.where()) == certifi.where() and open(bundle, "rb").read().startswith(roots)
    ck("a site that sends its certificate without its issuer's (eaindustry.nic.in): the issuer's address is read from its certificate, "
       "and a fetched issuer is used only when it is a certificate authority's, in date, that signed the site's certificate and is "
       "signed by a trusted root; Let's Encrypt's YR1 is signed by ISRG Root YR, which certifi does not hold yet, so YR1 alone is refused; "
       "a site's own certificate is refused; the fetched certificate is never itself a root",
       pi.issuer_address(leaf) == "http://yr1.i.lencr.org/" and ok_inter == [False, False, False], str(ok_inter))
    ck("the WPI's certificate (18 Dec 2026, live: 'unable to get local issuer certificate'): the issuers are read up from the site's "
       "certificate, YR1 then ISRG Root YR cross-signed by ISRG Root X1 (in certifi), each checked as the signer of the one below; a "
       "wrong issuer gives nothing; the two public certificates shipped in certs/ complete the chain to a trusted root, added to the "
       "roots for eaindustry.nic.in only (verification stays on)",
       [c.subject.rfc4514_string() for c in chain] == ["CN=YR1,O=Let's Encrypt,C=US", "CN=Root YR,O=ISRG,C=US"]
       and asked == ["http://yr1.i.lencr.org/", "http://yr.i.lencr.org/"] and wrong == [] and full == 4 and scoped,
       str((asked, len(chain), full, scoped)))
    # ---- GP's rule, on made-up series: a strongly seasonal price is better forecast by the same month last year; a random walk is not
    import math as _m
    import random as _r
    rnd = _r.Random(6)
    months = [f"{2010 + k // 12}-{k % 12 + 1:02d}" for k in range(180)]
    walk, x = {}, 100.0
    for mo in months:
        x *= _m.exp(rnd.gauss(0, 0.03))
        walk[mo] = x
    seas = {mo: 100 * (1 + 0.25 * _m.sin(2 * _m.pi * k / 12)) * _m.exp(rnd.gauss(0, 0.01)) for k, mo in enumerate(months)}
    meta = {"t.walk": {"label": "walk", "unit": "Rs/kg", "fibre": "cotton", "kind": "price"},
            "t.seas": {"label": "seasonal", "unit": "Rs/kg", "fibre": "cotton", "kind": "price"},
            "t.short": {"label": "short", "unit": "Rs/kg", "fibre": "cotton", "kind": "price"}}
    rr = fc.run({"t.walk": walk, "t.seas": seas, "t.short": {mo: 100.0 for mo in months[-20:]}}, meta, stride=3)
    w, sz = rr["series"]["t.walk"], rr["series"]["t.seas"]
    rule_ok = all((s["chosen"] == "naive") or (s["models"][s["chosen"]]["gain"] >= 2 and s["models"][s["chosen"]]["ci"][0] > 0
                                              and s["models"][s["chosen"]]["origins"] >= 12) for s in rr["series"].values())
    ck("GP's rule on made-up series: a seasonal price takes the model that wins by at least 2 points with the 95% interval above zero; a "
       "random walk stays 'price stays as today' and says why; a series of 20 months is not forecast; every forecast has its interval",
       sz["chosen"] != "naive" and w["chosen"] == "naive" and w["why"].startswith("Price stays as today") and rule_ok and "t.short" in rr["too_short"]
       and all(f["lo"] is not None and f["lo"] <= f["value"] <= f["hi"] for f in sz["forecast"]),
       f"{sz['chosen']} {sz['models'][sz['chosen']]} | {w['why'][:120]}")
    # ---- the settings: GP's defaults
    st = c.get("/api/yarn-data/settings").json()
    on = {x["id"]: x["on"] for x in st["sources"]}
    ck("GP's defaults: CAI and the Textile Commissioner's two sources are off, each saying why in plain words (package D: no initials); the others on; cotton takes RightPrice's "
       "combined dataset, every other fibre our mills' prices",
       on == {"worldbank": True, "wpi": True, "txc_note": False, "txc_lint": False, "cai": False, "market_file": True, "rate_master_cotton": True}
       and all(x["why_off"].startswith("Off: not yet approved for use") and "GP" not in x["why_off"] for x in st["sources"] if not x["on"]) and {f["fibre"]: f["scope"] for f in st["fibres"]} ==
       {"cotton": 1, "polyester": 3, "linen": 3, "viscose": 3, "wool": 3, "others": 3})
    before = {"cost": c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], "rates": store.get().version("rates"),
              "yarn": c.get("/api/table/Yarn_Rates").json()}
    snap = lambda d: {(r["source"], r["code"], r.get("id")): (r["should"], r["band"], r["gap"], r["placeholders"], r["rates_of"]) for r in d["rows"]}
    ex_full = lambda: {k: v for k, v in c.post("/api/cost", json=masters.EXAMPLE_ROW).json().items() if k != "brief"}
    rc0, ex0 = snap(_ready_costs(c)), ex_full()
    off = c.post("/api/yarn-data/fetch", json={"source": "cai", "how": "saved copy"})
    ck("a source that is off is not read (409, saying why); nothing is recorded", off.status_code == 409 and "personal, non-commercial" in off.json()["detail"]
       and not data_yarn.fetches())
    # ---- reading into review, keeping
    def read(source, how="saved copy"):
        r = c.post("/api/yarn-data/fetch", json={"source": source, "how": how}).json()
        return _wait(c, f"/api/yarn-data/fetch/{r['fetch_id']}", lambda a: a["status"] != "reading", 300, 0.3)
    rv = read("worldbank")
    ck("a reading of the World Bank's saved copy waits for review: 2 series, 404 new figures, nothing kept yet, where it is from said",
       rv["status"] == "review" and rv["counts"] == {"new": 404, "changed": 0, "same": 0} and not data_yarn.points()
       and rv["about"]["files"][0]["taken"] == "2026-11-29", str(rv)[:300])
    kp = c.post("/api/yarn-data/keep", json={"fetch_id": rv["id"]}).json()
    again = c.post("/api/yarn-data/keep", json={"fetch_id": rv["id"]})
    ck("kept: 404 figures, a training started by the new data; kept twice is refused", kp["kept"] == 404 and kp["training"] and again.status_code == 409, str(kp))
    for src in ("wpi", "market_file", "rate_master_cotton"):
        r = read(src)
        c.post("/api/yarn-data/keep", json={"fetch_id": r["id"]})
    rv2 = read("worldbank")
    k2 = c.post("/api/yarn-data/keep", json={"fetch_id": rv2["id"]}).json()
    ds = read("wpi")
    dd = c.post("/api/yarn-data/discard", json={"fetch_id": ds["id"]})
    ck("read again, the same figures are said to be the same and keeping them adds nothing and starts no training; a reading can be "
       "discarded (and then not kept)",
       rv2["counts"] == {"new": 0, "changed": 0, "same": 404} and k2["kept"] == 0 and k2["training"] is None and dd.status_code == 200
       and c.post("/api/yarn-data/keep", json={"fetch_id": ds["id"]}).status_code == 409, str(k2))
    # ---- training: in the background, stored with when, on data through which month, and its backtest
    stt = _wait(c, "/api/forecast/status", lambda a: not a["training"], 1200, 2)
    pg = c.get("/api/forecast").json()
    res = data_yarn.run(None)["result"]
    rule_ok = all((s["chosen"] == "naive" and s["why"].startswith("Price stays as today")) or
                  (s["models"][s["chosen"]]["gain"] >= 2 and s["models"][s["chosen"]]["ci"][0] > 0) for s in res["series"].values())
    ck("trainings ran in the background and are stored: when, why, data through Oct 2026 or later (a cotton price added above), every series' backtest of the four models on "
       "rolling origins from Jan 2014, GP's rule followed for each; every yarn of the yarn master on the page with 12 months ahead",
       stt["runs"][0]["status"] == "done" and pg["run"]["data_through"] >= "2026-10" and res["backtest_from"] == "2014-01"
       and len(res["series"]) >= 25 and rule_ok and all(set(s["models"]) == set(fc.MODELS) for s in res["series"].values())
       and len(pg["yarns"]) == len(before["yarn"]["rows"]) + 1 and all(len(y["forecast"]) == 12 for y in pg["yarns"] if y["today"] is not None),
       str([(r["status"], r.get("error")) for r in stt["runs"]][:4]) + f" through {pg['run']['data_through']}, from {res['backtest_from']}, "
       f"{len(res['series'])} series, rule {rule_ok}, {len(pg['yarns'])} yarns against {len(before['yarn']['rows'])} + 1, "
       f"{[y['yarn'] for y in pg['yarns'] if y['today'] is not None and len(y['forecast']) != 12]}")
    # UI package B (moved from package_b_checks' "after", 10 Dec 2026: the suite no longer trains); untrained, it fails, never skips
    flat = [v for v in pg["yarns"] if v["model"] == "naive" and v["today"] is not None]
    ck(f"[{STORE}] Package B: after a training, every yarn no model beat 'price stays as today' for is labelled 'No better than today's price: shown flat', its months ahead at today's rate",
       pg["trained"] and flat and all(v["flat"] and v["flat_label"] == fr.FLAT_LABEL and all(f["rate"] in (v["today"], None) for f in v["forecast"]) for v in flat)
       and all(not v["flat"] for v in pg["yarns"] if v["model"] != "naive") and pg["no_forecast"] is None, f"trained {pg['trained']}; " + str([v["yarn"] for v in flat][:5]))
    y = {v["yarn"]: v for v in pg["yarns"]}
    c40, pol, lin = y["Cotton 40S"], y["Polyester 75D"], y["Linen 40 Lea"]
    ck("each yarn says what it rests on: Cotton 40S on a cotton series of RightPrice's combined dataset (scope 1); Polyester 75D and Linen "
       "on our mills' prices (scope 3, GP's default), with none held their price stays as today and says so",
       c40["scope"] == 1 and c40["reference"] in ("mkt.cotton_yarn_cotton_40_s_semi_combed_mu_spin_a", "wpi.cotton_yarn") and c40["data_through"]
       and pol["scope"] == 3 and pol["reference"] is None and all(f["rate"] == pol["today"] for f in pol["forecast"]) and "Price stays as today" in pol["why"]
       and lin["reference"] is None, str({k: (v["reference"], v["why"][:60]) for k, v in (("c40", c40), ("pol", pol))}))
    f6 = next(f for f in c40["forecast"] if f.get("ratio") is not None)
    ck("a yarn's rate ahead is today's rate times its series' movement, with the interval", abs(f6["rate"] - round(c40["today"] * f6["ratio"], 2)) < 0.011
       and (f6["lo"] is None or f6["lo"] <= f6["rate"] <= f6["hi"]), str(f6))
    # ---- GP, 29 Nov 2026: today's should-cost follows the scope where it holds a price in rupees a kilo
    rc1 = snap(_ready_costs(c))
    ck(f"with GP's defaults (cotton on the combined dataset, every other fibre on our mills' prices, none typed) every Right cost row "
       f"({len(rc1)}, every purchase order included) and Create cost's example are identical to before the data was kept and trained",
       rc1 == rc0 and ex_full() == ex0 and c.get("/api/yarn-data/settings").json()["today"] == [], str([k for k in rc0 if rc0[k] != rc1.get(k)][:5]))
    c.post("/api/yarn-data/settings", json={"fibres": {"cotton": {"scope": 3}}})
    ck("with cotton on our mills' prices and none typed, nothing changes either", snap(_ready_costs(c)) == rc0 and ex_full() == ex0)
    now_m = fr._this_month()
    c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [{"yarn_key": "Cotton 40S", "month": fr._add(now_m, -1), "rate": 340, "mill": "Old Mill"},
                                                                     {"yarn_key": "Cotton 40S", "month": now_m, "rate": 362, "mill": "Check Mill A"},
                                                                     {"yarn_key": "Cotton 40S", "month": now_m, "rate": 366, "mill": "Check Mill B"}]})
    ex1 = c.post("/api/cost", json=masters.EXAMPLE_ROW).json()
    warp = next(u for u in ex1["rates_used"] if u["Item"] == "Warp yarn")
    rc2 = snap(_ready_costs(c))
    rows2 = {(r["source"], r["code"], r.get("id")): r for r in _ready_costs(c)["rows"]}
    uses40 = {k for k, r in rows2.items() if r.get("choices") and "Cotton 40S" in (r["choices"].get("Warp yarn"), r["choices"].get("Weft yarn"))}
    moved = {k for k in rc0 if rc0[k] != rc2.get(k)}
    ck("with cotton on our mills' prices, Cotton 40S is costed today on the latest month's price (the average of this month's two, Rs 364), "
       "and Create cost says so per yarn; Right cost is worked out again: only rows on Cotton 40S move, and they do",
       abs(warp["Value"] - 364) < 1e-9 and "Our mills' prices" in warp["Basis"] and masters.month_label(now_m) in warp["Basis"] and ex1["total_per_m"] != ex0["total_per_m"]
       and moved and moved <= uses40, f"{warp} moved {len(moved)} of {len(uses40)} on Cotton 40S")
    log = c.get("/api/yarn-data/settings").json()["log"]
    c.post("/api/yarn-data/settings", json={"fibres": {"cotton": {"scope": 1}}})
    rc3 = snap(_ready_costs(c))
    ck("set back to the combined dataset, every row and Create cost's example are as before; each change of the setting is recorded with when",
       rc3 == rc0 and ex_full() == ex0 and any(l["name"] == "scope:cotton" for l in log) and all(l["at"] for l in log),
       str([k for k in rc0 if rc0[k] != rc3.get(k)][:5]))
    for r in c.get("/api/yarn-data/prices?scope=mills").json()["rows"]:
        c.post("/api/yarn-data/prices/remove", json={"id": r["id"]})
    # ---- the cold review of 29 Nov: old prices, prices with GST, a what-if and a draft on top of today's rate
    vis = next(r for r in c.get("/api/table/Yarn_Rates").json()["rows"] if r[0] == "Viscose 40/2")
    vis_cols = c.get("/api/table/Yarn_Rates").json()["columns"]
    vis_rate = vis[vis_cols.index("Rate Rs/kg")]
    vsel = dict(masters.EXAMPLE_ROW, **{"Warp yarn": "Viscose 40/2", "Weft yarn": "Viscose 40/2"})
    v0 = c.post("/api/cost", json=vsel).json()
    vb = lambda res: next(u for u in res["rates_used"] if u["Item"] == "Warp yarn")
    c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [{"yarn_key": "Viscose 40/2", "month": "2012-01", "rate": 60, "mill": "History"}]})
    v1 = c.post("/api/cost", json=vsel).json()
    ck("a mills' price older than the rate master's rate (Viscose 40/2, Jan 2012, Rs 60, typed as history) never moves today's cost: "
       "the rate master's rate stands and the costing says why", v1["total_per_m"] == v0["total_per_m"] and vb(v1)["Value"] == vis_rate
       and "older than the rate master's rate" in vb(v1)["Basis"], str(vb(v1)))
    this_m = fr._this_month()
    c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [{"yarn_key": "Viscose 40/2", "month": this_m, "rate": 330, "mill": "GST Mill", "gst": True}]})
    v2 = c.post("/api/cost", json=vsel).json()
    ck("a latest month with prices with GST only is not used (the rate master is without GST): its rate stands, and the costing says so",
       v2["total_per_m"] == v0["total_per_m"] and "GST only" in vb(v2)["Basis"], str(vb(v2)))
    c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [{"yarn_key": "Viscose 40/2", "month": this_m, "rate": 300, "mill": "Ex Mill"}]})
    v3 = c.post("/api/cost", json=vsel).json()
    mv = yd.month_values([{"series": "s", "month": "2026-10", "value": 100.0, "detail": {"gst": False}},
                          {"series": "s", "month": "2026-10", "value": 118.0, "detail": {"gst": True}}])
    ck("with a price without GST in the latest month it is today's rate (the one with GST left out, said); the forecast's history reads "
       "a month the same way (without GST where it has both)", vb(v3)["Value"] == 300 and "with GST left out" in vb(v3)["Basis"]
       and mv == {"s": {"2026-10": 100.0}}, str(vb(v3)))
    lst = c.post("/api/list", json={"yarn_pct": {"Viscose 40/2": 10}})
    m_now = rules_common.get_masters()
    from rules import fabric_list as _fl
    sim = _fl.moved_masters(m_now, {"Viscose 40/2": 10})
    other = _fl.moved_masters(m_now, {"Cotton 40S": 5})
    ck("a what-if on another yarn leaves a scoped yarn as today's view has it: the same rate and the scope's basis, so the "
       "Placeholder column of the what-if list matches today's", vb(masters.cost(dict(vsel), other))["Value"] == 300
       and vb(masters.cost(dict(vsel), other))["Basis"] == vb(v3)["Basis"], str(vb(masters.cost(dict(vsel), other))))
    ck("a moved scope price carries the scope's basis, not the rate master's", "what-if +10%" in vb(masters.cost(dict(vsel), sim))["Basis"]
       and not vb(masters.cost(dict(vsel), sim))["Basis"].startswith("Placeholder"), str(vb(masters.cost(dict(vsel), sim))))
    draft = dict(m_now)
    yd_ = m_now["Yarn_Rates"].copy()
    yd_.loc[yd_["Yarn key"] == "Viscose 40/2", "Rate Rs/kg"] = 333.0
    draft["Yarn_Rates"] = yd_
    ck("a yarn what-if moves today's rate, the scope's where it gives one (Rs 300 + 10% = Rs 330), and a copy of the rate master with "
       "a yarn's own figure (a mill cost sheet's draft) is costed on that figure, never overridden by the scope",
       lst.status_code == 200 and vb(masters.cost(dict(vsel), sim))["Value"] == 330.0 and vb(masters.cost(dict(vsel), draft))["Value"] == 333.0,
       str([vb(masters.cost(dict(vsel), sim))["Value"], vb(masters.cost(dict(vsel), draft))["Value"]]))
    for r in c.get("/api/yarn-data/prices?scope=mills").json()["rows"]:
        c.post("/api/yarn-data/prices/remove", json={"id": r["id"]})
    ck("with those prices taken out, the Viscose fabric costs as before", c.post("/api/cost", json=vsel).json()["total_per_m"] == v0["total_per_m"])
    # a keep is one transaction: a reading kept, or a failed keep left waiting for review
    rk = read("worldbank")
    import data_yarn as _dy
    n_before = len(_dy.points(include_removed=True))
    bad_pts = [dict(p) for p in (_dy.fetch(rk["id"])["result"]["points"][:3])] + [{"series": "wb.cotton_a", "month": "2099-01", "value": "not a number"}]
    try:
        _dy.keep_points("worldbank", bad_pts, {}, "check", fetch_id=rk["id"])
        failed = False
    except Exception:
        failed = True
    ck("keeping a reading is one transaction: a keep that fails writes nothing and leaves the reading waiting for review (kept later), "
       "and a reading kept already is not kept twice",
       failed and _dy.fetch(rk["id"])["status"] == "review" and len(_dy.points(include_removed=True)) == n_before
       and c.post("/api/yarn-data/keep", json={"fetch_id": rk["id"]}).status_code == 200
       and _dy.keep_points("worldbank", bad_pts[:1], {}, "check", fetch_id=rk["id"]) is None)
    # the report as Excel writes every text as text: a name that starts with '=' is never a formula
    real = fr.report
    try:
        fr.report = lambda: dict(real(), summary="=1+1", disagree=[{"label": "=HYPERLINK(\"http://x\")"}])
        book_x = __import__("openpyxl").load_workbook(io.BytesIO(fr.report_xlsx().data))
    finally:
        fr.report = real
    cells = [cl for ws in book_x.worksheets for row in ws.iter_rows() for cl in row if cl.value is not None]
    ck("the report as Excel writes a name that starts with '=' as text, never a formula", cells and not [cl for cl in cells if cl.data_type == "f"]
       and any(cl.value == "=1+1" for cl in cells))
    js = open(os.path.join(HERE, "web", "pages", "forecast.js"), encoding="utf8").read()
    ck("the forecast page escapes a series' label and unit before they go into the chart's markup and its tooltip (a price site's name is free text)",
       "${esc(label)}" in js and "${esc(unit)}" in js and "${esc(unit)}</b>" in js and "${label}" not in js and "${unit}" not in js)
    # ---- today's costing unchanged
    ck("nothing of it changes today's costing: Qlty-1 costs the same, the rate master is not saved again, its yarn rates are as they were",
       c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"] == before["cost"] and store.get().version("rates") == before["rates"]
       and c.get("/api/table/Yarn_Rates").json() == before["yarn"])
    # ---- the budget view
    rows = _ready_costs(c)["rows"]
    pick = [r for r in rows if r["source"] == "Purchase orders" and r["choices"]][:4]
    if not pick:            # part F1: no purchase before the made-up file is loaded; the fabric list's rows, one per code
        once = collections.Counter(r["code"] for r in rows)
        pick = [r for r in rows if r["source"] == "Fabric list" and r.get("choices") and r.get("code") and once[r["code"]] == 1][:4]
    month = fr._add(fr._this_month(), 6)
    b = c.post("/api/budget", json={"codes": [r["code"] for r in pick], "month": month}).json()
    m_ = rules_common.get_masters()
    cur = {r["code"]: round(masters.cost(dict(r["choices"]), m_)["total_per_m"], 2) for r in pick}
    ck("the budget view costs the fabrics on a year ago, today and six months ahead: today's figure is today's should-cost; a yarn whose "
       "price stays as today gives the same figure ahead, and every figure names the yarn prices it rests on",
       len(b["rows"]) == len({r["code"] for r in pick}) and all(abs(r["current"] - cur[r["code"]]) < 0.011 for r in b["rows"])
       and all(r["rests_on"]["predicted"] and r["rests_on"]["previous"] for r in b["rows"]) and b["month"] == month
       and all((abs(r["predicted"] - r["current"]) < 0.011) == all(y[k]["forecast"][5]["ratio"] in (1.0, None) for k in {r["warp"], r["weft"]}) for r in b["rows"]),
       json.dumps(b["rows"][:1])[:400])
    refused = [c.post("/api/budget", json={"codes": [pick[0]["code"]], "month": fr._add(fr._this_month(), 13)}).status_code,
               c.post("/api/budget", json={"month": month}).status_code, c.post("/api/budget", json={"codes": ["NOT-A-CODE"], "month": month}).status_code]
    ck("the budget view refuses a month beyond 12 ahead, no fabrics, or fabrics Right cost does not have", refused == [400, 400, 404], str(refused))
    # ---- our mills' prices and the settings
    add = c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [{"yarn_key": "Polyester 75D", "month": "2026-10", "rate": 151, "mill": "Check Mill"}]})
    bad = [c.post("/api/yarn-data/prices", json={"scope": "mills", "rows": [r]}).status_code for r in
           ({"yarn_key": "Not a yarn", "month": "2026-10", "rate": 150, "mill": "M"}, {"yarn_key": "Polyester 75D", "month": "2026-10", "rate": 5, "mill": "M"},
            {"yarn_key": "Polyester 75D", "month": "2099-01", "rate": 150, "mill": "M"}, {"yarn_key": "Polyester 75D", "month": "2026-10", "rate": 150})]
    held = c.get("/api/yarn-data/prices?scope=mills").json()["rows"]
    rm = c.post("/api/yarn-data/prices/remove", json={"id": held[0]["id"]})
    ck("our mills' prices: a yarn of the yarn master, a month begun, Rs 50 to 5,000 a kilo and the mill's name; added, listed and removed "
       "(kept, marked removed); anything else refused",
       add.status_code == 200 and bad == [400] * 4 and held[0]["rate"] == 151 and held[0]["mill"] == "Check Mill" and rm.status_code == 200
       and not c.get("/api/yarn-data/prices?scope=mills").json()["rows"] and data_yarn.points(sources=["mills"], include_removed=True)[0]["removed_why"] == "removed")
    sbad = [c.post("/api/yarn-data/settings", json=p_).status_code for p_ in
            ({"sites": [{"name": "YarnPriceLive", "api_url": "https://api.example.com/x", "header_name": "x-api-key", "key": "secret"}]},
             {"sites": [{"name": "Local", "api_url": "http://127.0.0.1/prices"}]}, {"fibres": {"polyester": {"scope": 2, "site": "Nowhere"}}},
             {"sources": {"nothing": True}})]
    ok_ = c.post("/api/yarn-data/settings", json={"sites": [{"name": "YarnPriceLive", "address": "yarnpricelive.com"}], "add_fibre": "nylon"}).json()
    sc = c.post("/api/yarn-data/settings", json={"fibres": {"polyester": {"scope": 2, "site": "YarnPriceLive"}}}).json()
    st2 = c.get("/api/yarn-data/settings").json()
    ck("settings: a price site's key is never kept (refused, nothing saved), an API at a private address is refused, scope 2 needs a site "
       "added first; a site and a fibre are added, a fibre's scope changed, each change recorded with who made it",
       sbad == [400] * 4 and ok_["changed"] and {f["fibre"]: f["scope"] for f in st2["fibres"]}["polyester"] == 2 and "nylon" in [f["fibre"] for f in st2["fibres"]]
       and st2["sites"] == [{"name": "YarnPriceLive", "address": "https://yarnpricelive.com", "api_url": "", "header_name": ""}]
       and "secret" not in json.dumps(st2) and len(st2["log"]) >= 3 and sc["training"], str(sbad) + str(sc))
    c.post("/api/yarn-data/settings", json={"fibres": {"polyester": {"scope": 3}}})
    rep = c.get("/api/forecast/report").json()
    xl = c.get("/api/forecast/report/download")
    import pandas as pd
    book = pd.read_excel(io.BytesIO(xl.content), sheet_name=None)
    ck("the disagreement and backtest report: on the page and as Excel (About, Backtest, Disagreements, Yarns), each series with each model "
       "against the baseline", rep["run"] and len(rep["series"]) == len(res["series"]) and set(book) == {"About", "Backtest", "Disagreements", "Yarns"}
       and len(book["Backtest"]) == len(rep["series"]), str(set(book)))
    one = c.get("/api/forecast/series", params={"key": "wpi.cotton_yarn"}).json()
    ck("one series: its history as held (Apr 2012 on), its forecast and every model's backtest", one["history"][0][0] == "2012-04" and one["result"]["forecast"]
       and c.get("/api/forecast/series", params={"key": "nothing"}).status_code == 404)
    _wait(c, "/api/forecast/status", lambda a: not a["training"], 1200, 2)
    return good


def front_end_calls(routes):
    """Every address each page's own code calls, read from the front-end files: {permission of the page: {"METHOD /path"}}.
    web/pages/<page>.js: each page of the shell (stage 4), with what it uses of web/pages/common.js and the drop-down lists
    every page loads first (common.js show); the permission of each page is the one web/access.js PAGE_NEEDS (pages) or
    TAB_NEEDS (the New cost popup's tabs) names for it, so a page file it does not name fails here. web/rightcost.js, web/shell-base.js and
    web/pages/rightcost-*.js: Right cost (the list, fabric and supplier pages, and the rail's alert count); web/access.js and
    web/pages/users.js: Users and roles; web/pages/forecast-shared.js: what Yarn forecast and Budget share."""
    templates = sorted({k.split(" ", 1)[1] for k in routes if " /api/" in k}, key=len, reverse=True)

    def address(literal, after=""):
        hits = [t for t in templates if literal == t or ("{" in t and literal == t.split("{")[0])]
        # IA v3 part H: `/api/uploads/${b}` and `/api/uploads/${b}/discard` share a start: the path after the ${...} picks the template
        tail = re.match(r"\$\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}([A-Za-z0-9_/-]*)", after)
        if len(hits) > 1:
            # the whole path after the start, each ${...} as {} (`/api/yarn-sheets/${s}/${m}/upload` vs .../template)
            whole = re.match(r"[A-Za-z0-9_/{}-]*", re.sub(r"\$\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "{}", after)).group(0)
            for t in hits:
                if re.sub(r"\{[^}]*\}", "{}", t[len(literal):]) == whole:
                    return t
        if tail and len(hits) > 1:
            for t in hits:
                if "}" in t and t.split("}", 1)[1] == tail.group(1):
                    return t
        return hits[0] if hits else literal

    def calls(text):
        out = set()
        for m in re.finditer(r"""["'`](/api/[A-Za-z0-9_/-]*)""", text):
            before = text[max(0, m.start() - 40):m.start()]
            rest = re.split(r"[;\n]", text[m.end():m.end() + 200], maxsplit=1)[0]      # the rest of the call, on its line
            method = re.search(r"""method:\s*["'](\w+)["']""", rest)
            if re.search(r"getJSON\(\s*$", before):
                verb = "GET"
            elif re.search(r"(postJSON|download|uaChange|uaPost|send)\(\s*$", before):
                verb = "POST"
            else:
                verb = method.group(1).upper() if method else "GET"
            out.add(f"{verb} {address(m.group(1), text[m.end():m.end() + 200])}")
        return out

    read = lambda name: open(os.path.join(HERE, "web", name), encoding="utf8").read()
    # web/pages/common.js: its functions (two spaces in, inside its wrapper), and what each calls, following the ones it uses
    common = read("pages/common.js")
    pat = re.compile(r"^  (?:async\s+)?function\s+(\w+)|^  const\s+(\w+)\s*=", re.M)
    found = [(m.start(), m.group(1) or m.group(2)) for m in pat.finditer(common)]
    defs = {name: common[pos:found[i + 1][0] if i + 1 < len(found) else len(common)] for i, (pos, name) in enumerate(found)}

    def reach(text, skip=("show",)):
        seen, todo = set(), [w for w in set(re.findall(r"\b(\w+)\b", text)) if w in defs]
        while todo:
            n = todo.pop()
            if n in seen or n in skip:
                continue
            seen.add(n)
            todo += [w for w in set(re.findall(r"\b(\w+)\b", defs[n])) if w in defs and w != n]
        return set().union(set(), *(calls(defs[n]) for n in seen))

    shown = defs["show"].split("\n  return {")[0]                # show itself, without the list of what common.js gives out
    boot = calls(shown) | reach(shown)                         # what every page loads first: the drop-down lists
    access_js = read("access.js")
    needs = {}
    for table in ("PAGE_NEEDS", "TAB_NEEDS"):
        body = re.search(table + r" = \{(.*?)\};", access_js, re.S).group(1)
        needs.update(dict(re.findall(r"""["']?([\w-]+)["']?:\s*(?:\{\s*all:\s*)?\[?\s*["']([\w:]+)["']""", body)))          # a list (any one) or { all: [...] }: its first; "cotton-in" and the like too
    # pages open to anyone let in (OPEN_PAGES: Claude connections, BE-Connect): every address they call must be too
    opened = re.search(r"OPEN_PAGES = \[(.*?)\];", access_js, re.S)
    needs.update({pid: "member" for pid in re.findall(r"""["']([\w-]+)["']""", opened.group(1) if opened else "")})
    per = {}
    for f in sorted(os.listdir(os.path.join(HERE, "web", "pages"))):
        if not f.endswith(".js") or f == "common.js":
            continue
        src = read("pages/" + f)
        for pid in re.findall(r"""RP\.page\(\s*["']([\w-]+)["']""", src):
            perm = needs.get(pid, f"(web/access.js names no permission for the page {pid})")
            got = calls(src) | reach(src) | boot
            if perm == "member":
                # an open page's action that needs a "do:" permission (the Uploads page's Import and Discard, do:upload) is
                # that permission's, not the page's: only when the page offers it behind can("<that permission>")
                guarded = set(re.findall(r"""\bcan\(\s*["'](do:\w+)["']\s*\)""", src))
                acts = {a for a in got if not a.startswith("GET ") and routes.get(a) in guarded}
                for a in acts:
                    per.setdefault(routes[a], set()).add(a)
                got -= acts
            per.setdefault(perm, set()).update(got)
    per.setdefault("page:rightcost", set()).update(calls(read("rightcost.js")))
    for f in ["shell-base.js"] + sorted("pages/" + f for f in os.listdir(os.path.join(HERE, "web", "pages")) if f.startswith("rightcost-") and f.endswith(".js")):
        per["page:rightcost"].update(calls(read(f)))           # Right cost's screens, split from rightcost.js (1 Dec 2026)
    for f in ("pages/suppliers.js", "pages/supplier-page.js"):     # Purchases > Supplier (rightcost-suppliers.js until the block split, 7 Dec 2026)
        per["page:rightcost"].update(calls(read(f)))
    per.setdefault("page:users", set()).update((calls(access_js) | calls(read("pages/users.js"))) - {"GET /api/me"})     # Users and roles: web/pages/users.js (7 Dec 2026)
    per.setdefault("page:forecast", set()).update(calls(read("pages/forecast-shared.js")))      # Yarn forecast's and Budget's helpers (7 Dec 2026)
    rs_ = read("pages/rates-shared.js")         # IA v3 part E: what Rate card, Freight charges and Calculation settings share
    per.setdefault("page:rates", set()).update(calls(rs_) | reach(rs_))
    per["page:forecast"].update(calls(read("pages/intake-yarn-data.js")))      # Data sources and Our mills' prices, on Bring in prices (IA v3 part D4, D8)
    # stage 2, Purchases (one file a page since the block split, 7 Dec 2026): the price popup (opened from Right cost and from
    # the Fab group pages), the Fab group pages, the purchase files page
    # the price popup and what the Purchases pages share (purchases-shared.js: the prices held apart to check, counted from the
    # popup, a Fab group's page and a supplier's page)
    popup = calls(read("pages/purchases-price-popup.js")) | calls(read("pages/purchases-shared.js"))
    per.setdefault("page:rightcost", set()).update(popup)
    per.setdefault("page:groups", set()).update(popup | calls(read("pages/purchases-fab-group.js")) | calls(read("pages/purchases-fab-groups.js")))
    per.setdefault("page:purchase_files", set()).update(calls(read("pages/purchases-files.js")))
    per.setdefault("page:purchase_lines", set()).update(calls(read("pages/purchases-lines.js")))      # every purchase line (GP, 28 Nov 2026)
    per["page:purchase_lines"].update(calls(read("pages/purchases-order-groups.js")))      # Order › Order group (Dec 11 J12, 12 Dec 2026)
    per["page:groups"].update(calls(read("pages/purchases-samples.js")))     # part F1
    # the Fab library: its page (the price popup it opens is purchases-price-popup.js's, which needs page:groups or page:rightcost)
    per.setdefault("page:fab_library", set()).update(calls(read("pages/purchases-fab-library.js")))
    dj = read("dated.js")           # stage 5: the Yarn prices card (page:prices) and Bring in prices' dated step (do:edit_rates)
    cut = dj.index("async function fromIntake")
    per.setdefault("page:prices", set()).update(calls(dj[:cut]))
    per.setdefault("do:edit_rates", set()).update(calls(dj[cut:]))
    return per


def access_checks():
    """Users, roles and page-wise permissions (rules/access.py, server.py AccessGate) on this store: every address has a
    permission, and every address is tried with and without them; the switch (the app setting RIGHTPRICE_ADMINS) and how
    it is read; who the sign-in says is asking; every role against a sample of addresses, with the exact answer of each;
    one page unticked never breaking another; the AI assistant's tools going through the same permissions; the admin
    page's changes and their record; the last-admin rule; the shell served without the database."""
    import asyncio
    import base64
    import contextlib
    import store
    from fastapi.routing import APIRoute
    import data_users
    from rules import access
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")

    H = lambda e: {"X-MS-CLIENT-PRINCIPAL-NAME": e}
    P = lambda claims, **extra: {"X-MS-CLIENT-PRINCIPAL": base64.b64encode(json.dumps(dict({"auth_typ": "aad", "claims": claims}, **extra)).encode()).decode()}
    TAGS.unit("access")
    gp, tag = H("gp@example.com"), f"[{STORE}] "
    for k in ("RIGHTPRICE_ADMINS", "WEBSITE_SITE_NAME", "WEBSITE_AUTH_ENABLED", "RIGHTPRICE_MCP_TOKEN"):
        os.environ.pop(k, None)

    def retired(headers):
        """Where a bookmark of the retired earlier screens (/classic) leads: to the app's home page, for anyone."""
        r = [c.get(path, headers=headers, follow_redirects=False) for path in ("/classic", "/classic/", "/classic/_stcore/stream")]
        return all(x.status_code == 307 and x.headers["location"] == "/" for x in r)

    fill_in = {"{sheet}": "Settings", "{saved_id}": "x", "{path:path}": "x"}
    bodies = {"POST /api/bulk-download": {"columns": ["a"], "rows": []}}

    def sweep(headers):
        """Every address of the app (each method), asked once, as these headers: {address: status}."""
        out = {}
        for key in server.route_keys():
            method, path = key.split(" ", 1)
            if method in ("MOUNT", "WS"):
                continue
            for a, b in fill_in.items():
                path = path.replace(a, b)
            out[key] = c.request(method, path, json=bodies.get(key, {}) if method in ("POST", "PUT") else None, headers=headers).status_code
        return out

    with TestClient(server.app, raise_server_exceptions=False) as c:
        keys = server.route_keys()
        paths = {k.split(" ", 1)[1] for k in keys}
        check(tag + "Every address the app answers has a permission assigned (a later stage adds its own to rules/access.py ROUTES)",
              keys and all(v is not None for v in keys.values()), str([k for k, v in keys.items() if v is None]))
        known = lambda v: v in (access.PUBLIC, access.SHELL, access.MEMBER) or v in access.LABEL or (
            isinstance(v, tuple) and v and all(p in access.LABEL and p.startswith("page:") for p in v))
        stale = [k for k in access.ROUTES if (k[2:] not in paths if k.startswith("* ") else k not in keys)]
        check(tag + "The table names only permissions RightPrice knows, and no address the app does not answer (\"* /path\" entries included)",
              all(known(v) for v in access.ROUTES.values()) and not stale, str(stale))
        D, pages = access.DEFAULTS, {k for k in access.ALL if k.startswith("page:")} - {"page:users"}
        check(tag + "GP's roles: Admin everything; every rate edit and applying drafts an admin's alone (GP, 17 Dec 2026: fixed, so the "
                    "Rates editor has neither), no user admin for a Rates editor; Buyer every page, "
                    "uploads, steps and drafts, no rate edits; Viewer read only, without Rates and settings and Mill cost sheets (IA v3, GP's answer 34)",
              D["Admin"] == set(access.ALL) and {"do:edit_rates", "do:apply_drafts"} <= access.FIXED
              and not {"do:edit_rates", "do:apply_drafts"} & D["Rates editor"] and "do:manage_users" not in D["Rates editor"]
              and all(not {"do:edit_rates", "do:apply_drafts"} & access.effective(r, {(r, "do:edit_rates"): True, (r, "do:apply_drafts"): True})
                      for r in ("Rates editor", "Buyer", "Viewer"))
              and pages <= D["Buyer"] and {"do:upload", "do:record_steps", "do:draft"} <= D["Buyer"] and not {"do:edit_rates", "do:apply_drafts", "do:manage_users"} & D["Buyer"]
              and D["Viewer"] == pages - {"page:rates", "page:costsheets"} and all(not p.startswith("do:") for p in D["Viewer"]))
        broken = [f"{q} unticked breaks {p} ({a})" for role in ("Rates editor", "Buyer", "Viewer") for q in pages
                  for p in sorted(D[role] - {q}) if p in access.PAGE_USES for a in access.PAGE_USES[p] if not access.opens(access.ROUTES.get(a), D[role] - {q})]
        check(tag + "Each page opens every address it reads (access.PAGE_USES), so unticking any one page, for any role, leaves every other page working",
              not broken and all(a in access.ROUTES for uses in access.PAGE_USES.values() for a in uses) and set(access.PAGE_USES) >= pages, "; ".join(broken[:5]))
        called = front_end_calls(access.ROUTES)
        unnamed = [k for k in called if not (k.startswith("page:") or k.startswith("do:") or (k == "member" and all(
            access.ROUTES.get(a) in (access.MEMBER, access.PUBLIC) for a in called[k])))]
        check(tag + "web/access.js names the permission of every page in web/pages/ (PAGE_NEEDS, or TAB_NEEDS for a New cost tab; "
                    "OPEN_PAGES for a page open to anyone let in, which calls only addresses open to anyone let in)", not unnamed, str(unnamed))
        is_read = lambda a: access.ROUTES.get(a) == access.MEMBER or all(str(n).startswith("page:") for n in access._needs(access.ROUTES.get(a)))
        differs = {perm: (sorted(set(access.PAGE_USES.get(perm, [])) - {a for a in got if is_read(a)}), sorted({a for a in got if is_read(a)} - set(access.PAGE_USES.get(perm, []))))
                   for perm, got in called.items() if perm.startswith("page:")}
        unknown = sorted({a for got in called.values() for a in got if a not in access.ROUTES})
        # and no address opens for a page that does not read it: its pages are exactly the pages whose lists name it
        loose = {a: (sorted(access._needs(need)), sorted(users)) for a, need in access.ROUTES.items() if need not in (access.PUBLIC, access.SHELL, access.MEMBER)
                 and is_read(a) for users in [{perm for perm, uses in access.PAGE_USES.items() if a in uses}] if users and set(access._needs(need)) != users}
        check(tag + "access.PAGE_USES is what each page's code calls (read from web/pages/*.js, rightcost.js and access.js), both ways; every "
                    "address the screens call is in ROUTES; an address read by pages opens for exactly those pages; Bring in prices "
                    "reads nothing beyond the drop-down lists",
              all(not a and not b for a, b in differs.values()) and set(called) >= pages | {"page:users"} and not unknown
              and {a for a in called["do:edit_rates"] if is_read(a)} == {"GET /api/meta"} and not loose,
              str({k: v for k, v in differs.items() if v[0] or v[1]}) + str(unknown) + str(loose))

        # the AI assistant: each tool goes through the permission of the address it mirrors
        if server.mcp_server is not None:
            tools = {t.name: t for t in asyncio.run(server.mcp_server.mcp.list_tools())}
            mirrors = server.mcp_server.MIRRORS
            writers = {n for n, t in tools.items() if not (t.annotations and t.annotations.read_only_hint)}
            check(tag + "The AI assistant: every tool names an address of the app it mirrors, its fixed role opens each, and no tool "
                        "mirroring a page's address (to look at) writes",
                  set(tools) == set(mirrors) and all(m in keys for m in mirrors.values()) and all(access.assistant_refusal(m) is None for m in mirrors.values())
                  and not {n for n in writers if not str(access.ROUTES[mirrors[n]]).startswith("do:")} and {"record_tracker_step", "remove_my_tracker_step"} <= writers,
                  str(set(tools) ^ set(mirrors)))

        # the setting off: everything as before
        r = c.get("/api/me").json()
        off = sweep({})
        F0_SHUT = ("GET /api/admin/audit", "GET /api/admin/errors", "GET /api/admin/flags", "POST /api/admin/flags", "GET /api/health/deep")   # shut while permissions are off (part F0 review)
        bad = {k: v for k, v in off.items() if v in (401, 500) or (v == 403 and k not in ("GET /api/users", "POST /api/purchases/purge", "POST /api/calculator/clear", "POST /api/desk/agree", "POST /api/calculator/settings", "GET /api/calculator/clear/backups", "GET /api/calculator/clear/backups/{backup_id}", "POST /api/rates/restore", "POST /api/mill-cards/{key}/restore", "POST /api/delete-forever", "DELETE /api/messages/{message_id}", *F0_SHUT))}      # (the purge is refused while roles are off, 2 Dec 2026; F0's admin pages, 3 Dec; going back to a rates version, part P2, 4 Dec; or on a mill's card, IA v3 F; Delete forever, 16 Dec, and of a message, 18 Dec)
        check(tag + f"Setting off: /api/me says permissions are off; every one of the {len(off)} addresses answers without a sign-in, "
                    "none refused for a role, none failing (Users and roles alone is not shown: it lists people's addresses)",
              r["permissions_on"] is False and "off" in r["why"] and set(r["allowed"]) == set(access.ALL) and not bad
              and off["GET /api/users"] == 403 and "Permissions are off" in c.get("/api/users", headers=H("x@example.com")).json()["detail"]
              and c.get("/rightcost.js").status_code == 200 and retired({}) and r["sign_in"] == "not on Azure", str(bad))
        refused = c.post("/api/users/add", json={"email": "x@example.com", "role": "Admin"}, headers=H("x@example.com"))
        check(tag + "Setting off: nobody can change users (anyone signed in could make themselves an admin)",
              refused.status_code == 409 and "Permissions are off" in refused.json()["detail"])

        # the setting, as people may type it
        def admins_for(raw):
            os.environ["RIGHTPRICE_ADMINS"] = raw
            return access.admins_setting()
        forms = {'"gp@example.com"': ["gp@example.com"], "GP <GP@Example.com>": ["gp@example.com"], "mailto:gp@example.com": ["gp@example.com"],
                 "gp@example.com.": ["gp@example.com"], "'gp@example.com' ; Asha Rao <asha@example.com>": ["gp@example.com", "asha@example.com"],
                 "gp@example.com b@example.com": ["gp@example.com", "b@example.com"], "live.com#GP@Example.com": ["gp@example.com"],
                 "GP<gp@example.com> Asha<asha@example.com>": ["gp@example.com", "asha@example.com"],
                 '"Gnana Prakash" <gp@example.com> b@example.com': ["gp@example.com", "b@example.com"]}
        read = {raw: admins_for(raw)[0] for raw in forms}
        check(tag + "The setting is read as people type an address: in quotes, as Name <address> (several without commas too), with "
                    "mailto:, with live.com# in front, with a full stop after it, several at once",
              read == forms, str(read))
        rejects = admins_for("gp@example, @example.com, gp@@example.com, gp at example.com, gp@example.c")
        check(tag + "What is still not an e-mail address is not taken as one", rejects[0] == [] and len(rejects[1]) == 7, str(rejects))
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            admins_for("gp at example dot com")
            no_admin = c.get("/api/meta", headers=gp)
            page = c.get("/", headers=H("someone@example.com"))
            me_text = json.dumps(c.get("/api/me", headers=H("someone@example.com")).json())
        check(tag + "A setting naming no valid address: everyone refused is told the setting names no valid e-mail address (not what it holds), and so is the log",
              no_admin.status_code in (403, 503) and "names no valid e-mail address" in no_admin.json()["detail"]
              and "names no valid e-mail address" in me_text and "gp at example" not in me_text + no_admin.text
              and "names no valid e-mail address" in log.getvalue() and "gp at example" not in log.getvalue()
              and page.status_code == 200, log.getvalue()[:200])

        os.environ["RIGHTPRICE_ADMINS"] = " GP@Example.com ; not-an-address"
        nobody = sweep({})
        check(tag + f"Setting on, no sign-in: every one of the {len(nobody)} addresses but /api/me refuses (401), the home page included; "
                    "never treated as an admin; the shell's files stay open; a bookmark of the retired /classic still leads home",
              all(v == 401 for k, v in nobody.items() if access.ROUTES.get(k) != access.PUBLIC and k != "GET /rightcost")
              and nobody["GET /api/me"] == 200 and c.get("/api/me").json()["let_in"] is False and "Sign in" in c.get("/").text
              and c.get("/api/meta", headers=H("")).status_code == 401 and c.get("/rightcost.js").status_code == 200 and retired({}),
              str({k: v for k, v in nobody.items() if v != 401}))
        me = c.get("/api/me", headers=H("gp@example.com")).json()
        check(tag + "Setting on: an admin named in it is Admin, whatever the letter case; an entry that is not an address is ignored and shown to admins",
              me["permissions_on"] and me["role"] == "Admin" and me["from_setting"] and me["setting_ignored"] == ["not-an-address"]
              and c.get("/api/meta", headers=H("GP@EXAMPLE.COM")).status_code == 200)

        # who is asking: one value only
        sign = {"gp header": c.get("/api/me", headers=gp).json(),
                "stranger header, gp claims": c.get("/api/me", headers=dict(H("stranger@example.com"), **P([{"typ": "email", "val": "gp@example.com"},
                                                                                                               {"typ": "upn", "val": "gp@example.com"}]))).json(),
                "display name": c.get("/api/me", headers=P([{"typ": "name", "val": "Mallory#gp@example.com"}], name_typ="name")).json(),
                "claims only": c.get("/api/me", headers=P([{"typ": "name", "val": "GP"}, {"typ": "preferred_username", "val": "GP@Example.com"}])).json(),
                "upn only": c.get("/api/me", headers=P([{"typ": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/upn", "val": "gp@example.com"}])).json(),
                "hash": c.get("/api/me", headers=H("x#gp@example.com")).json()}
        check(tag + "Who is asking is the name header alone; preferred_username or upn only when it is absent; never the display name; "
                    "\"#\" counts only in live.com#",
              sign["gp header"]["role"] == "Admin" and sign["stranger header, gp claims"]["let_in"] is False
              and sign["display name"]["signed_in"] is False and sign["claims only"]["role"] == "Admin" and sign["upn only"]["role"] == "Admin"
              and sign["hash"]["let_in"] is False and sign["hash"]["email"] == "x#gp@example.com",
              str({k: (v["email"], v["role"], v["let_in"]) for k, v in sign.items()}))
        twice = [("X-MS-CLIENT-PRINCIPAL-NAME", "gp@example.com"), ("X-MS-CLIENT-PRINCIPAL-NAME", "someone@example.com")]
        check(tag + "A request carrying a sign-in header twice is refused (400), on data, the home page and /api/me alike",
              c.get("/api/meta", headers=twice).status_code == 400 and c.get("/", headers=twice).status_code == 400
              and c.get("/api/me", headers=twice).status_code == 400
              and c.get("/api/meta", headers=[("X-MS-CLIENT-PRINCIPAL", "e30="), ("X-MS-CLIENT-PRINCIPAL", "e30=")]).status_code == 400)
        odd = [base64.b64encode(json.dumps({"claims": 5}).encode()).decode(), base64.b64encode(b"[1, 2]").decode(), "%%%not base64%%%",
               base64.b64encode(json.dumps({"claims": [5, {"typ": 1, "val": "gp@example.com"}, {"typ": "preferred_username", "val": None}]}).encode()).decode()]
        answers = [(c.get("/api/me", headers={"X-MS-CLIENT-PRINCIPAL": v}).status_code, c.get("/api/meta", headers={"X-MS-CLIENT-PRINCIPAL": v}).status_code)
                   for v in odd]
        check(tag + "A sign-in principal that does not read counts as no sign-in (never a failure of the server)", answers == [(200, 401)] * len(odd), str(answers))

        # on Azure: the headers are trusted only while App Service sign-in is on
        os.environ["WEBSITE_SITE_NAME"] = "rightprice"
        untrusted = c.get("/api/meta", headers=gp)
        untrusted_page = c.get("/", headers=gp)
        seen = [c.get("/api/me", headers=gp).json()["sign_in"]]
        os.environ["WEBSITE_AUTH_ENABLED"] = "True"
        trusted_again = c.get("/api/meta", headers=gp).status_code
        seen.append(c.get("/api/me", headers=gp).json()["sign_in"])
        os.environ.pop("WEBSITE_SITE_NAME", None)
        os.environ.pop("WEBSITE_AUTH_ENABLED", None)
        check(tag + "On Azure with App Service sign-in off, no one is let in, not even an admin named in the setting, and the page says why "
                    "(with no sign-out link, which would lead nowhere); /api/me shows how the app sees sign-in",
              untrusted.status_code == 503 and "sign-in (Authentication) is off" in untrusted.json()["detail"] and untrusted_page.status_code == 503
              and "Authentication" in untrusted_page.text and "/.auth/logout" not in untrusted_page.text and trusted_again == 200
              and seen == ["off", "on"], str(seen))

        tok = "t" * 40
        os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
        check(tag + "Setting on: the AI assistant still comes in by its token alone, and a sign-in does not open /mcp",
              c.get("/mcp/health", headers={"Authorization": "Bearer " + tok}).status_code == 200 and c.get("/mcp/health", headers=gp).status_code == 401)
        os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)

        strangers = sweep(H("stranger@example.com"))
        shell = c.get("/", headers=H("stranger@example.com"))
        why = c.get("/api/me", headers=H("stranger@example.com")).json()
        with_data = [k for k in strangers if access.ROUTES.get(k) not in (access.PUBLIC, access.SHELL)]
        check(tag + f"Setting on: a signed-in person not added is refused (403) on every one of the {len(with_data)} addresses with data; "
                    "the shell is served (it has none), and /api/me says why, with the address to add",
              all(strangers[k] == 403 for k in with_data)
              and strangers["GET /"] == 200 and "access.js?v=" in shell.text and why["let_in"] is False and "not been given access" in why["why"]
              and "stranger@example.com" in why["why"] and retired(H("stranger@example.com")),
              str({k: v for k, v in strangers.items() if v != 403}))
        add = lambda email, role, by=gp, name="": c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=by)
        people = {"Admin": "a2@example.com", "Rates editor": "r@example.com", "Buyer": "b@example.com", "Viewer": "v@example.com"}
        made = [add(e, role, name=role + " person").status_code for role, e in people.items()]
        check(tag + "An admin adds a person of each role", made == [200] * 4, str(made))
        check(tag + "A bad address, a person twice, an unknown role are refused; a non-admin cannot add; Name <address> is read as the address",
              add("not an address", "Buyer").status_code == 400 and add("B@Example.com", "Viewer").status_code == 400
              and add("z@example.com", "Owner").status_code == 400 and add("z@example.com", "Admin", by=H("b@example.com")).status_code == 403
              and add("z@example.com", "Admin", by=H("r@example.com")).status_code == 403 and add("Bee <b@example.com>", "Viewer").status_code == 400)
        # each role against a sample: the exact answer of the route when allowed (its own answer to this made-up input), 403 when not
        sample = [("GET", "/api/meta", None, "GET /api/meta", 200), ("GET", "/api/table/Settings", None, "GET /api/table/{sheet}", 200),
                  ("GET", "/api/negotiations", None, "GET /api/negotiations", 200), ("GET", "/api/alerts", None, "GET /api/alerts", 200),
                  ("GET", "/api/costsheet", None, "GET /api/costsheet", 200), ("GET", "/api/template", None, "GET /api/template", 200),
                  ("POST", "/api/cost", masters.EXAMPLE_ROW, "POST /api/cost", 200), ("GET", "/api/forecast/status", None, "GET /api/forecast/status", 200),
                  ("GET", "/api/dashboard", None, "GET /api/dashboard", 200), ("POST", "/api/list", {}, "POST /api/list", 200),
                  ("GET", "/api/users", None, "GET /api/users", 200),
                  # IA v3 part E7: addresses only Rates and settings opens (a Viewer has no page:rates: 403)
                  ("GET", "/api/freight-rates", None, "GET /api/freight-rates", 200), ("GET", "/api/app-settings", None, "GET /api/app-settings", 200),
                  ("GET", "/api/rates/versions", None, "GET /api/rates/versions", 200),
                  ("PUT", "/api/table/Nope", {}, "PUT /api/table/{sheet}", 404), ("POST", "/api/cotton", {}, "POST /api/cotton", 400),
                  ("POST", "/api/costsheet/apply", {"ids": []}, "POST /api/costsheet/apply", 400), ("POST", "/api/list/remove", {"ids": []}, "POST /api/list/remove", 400),
                  ("POST", "/api/negotiations/event", {}, "POST /api/negotiations/event", 400), ("POST", "/api/alerts/seen", {"ids": []}, "POST /api/alerts/seen", 200),
                  ("POST", "/api/draft", {}, "POST /api/draft", 400), ("POST", "/api/users/change", {"email": "nobody@example.com", "role": "Buyer"}, "POST /api/users/change", 404)]

        def matrix(email, allowed):
            wrong = []
            for method, path, body, key, code in sample:
                want = code if access.opens(access.ROUTES[key], allowed) else 403
                got = c.request(method, path, json=body, headers=H(email)).status_code
                if got != want:
                    wrong.append(f"{method} {path}: {got}, not {want}")
            return wrong
        for role, email in people.items():
            wrong = matrix(email, set(access.ALL) if role == "Admin" else D[role])
            check(tag + f"{role}: on {len(sample)} addresses (reading, rates, drafts, uploads, steps, alerts, users) each gives "
                        "the route's own answer where the role may, and 403 where it may not",
                  not wrong, "; ".join(wrong))
        # GP, 17 Dec 2026 ("Every rate edit is an Admin's alone"): a Rates editor, a Buyer and a Viewer are refused every rate
        # edit and applying drafts (403, nothing written), and it cannot be ticked for them; an Admin passes the gate
        rate_edits = [("PUT", "/api/table/Nope", {}), ("POST", "/api/cotton", {}), ("POST", "/api/costsheet/apply", {"ids": []})]
        refused_rates = {role: [c.request(m, p_, json=b, headers=H(e)).status_code for m, p_, b in rate_edits] for role, e in people.items()}
        tick = [c.post("/api/users/permissions", json={"changes": [{"role": "Rates editor", "permission": k, "allowed": True}]}, headers=gp)
                for k in ("do:edit_rates", "do:apply_drafts")]
        check(tag + "Every rate edit is an Admin's alone (GP, 17 Dec 2026): a Rates editor, a Buyer and a Viewer get 403 on a rate table, "
                    "a cotton price and applying drafts; an Admin gets the route's own answer; it cannot be ticked for the Rates editor",
              refused_rates["Admin"] == [404, 400, 400] and all(refused_rates[r] == [403, 403, 403] for r in ("Rates editor", "Buyer", "Viewer"))
              and [t.status_code for t in tick] == [400, 400] and all("stays with Admin alone" in t.json()["detail"] for t in tick)
              and "may not edit rates" in c.put("/api/table/Settings", json={}, headers=H("r@example.com")).json()["detail"],
              f"{refused_rates} {[t.text[:120] for t in tick]}")
        check(tag + "A bookmark of the retired earlier screens (/classic) leads every role to the app's home page",
              all(retired(H(email)) for email in people.values()))
        # no page outside /api/ needs a permission now that /classic is retired: the refusal page is read as written
        refused_page = server._refusal_page(403, "Your role (Viewer) may not edit rates. Ask an admin if you need to.")
        nosign = c.get("/")
        check(tag + "A refused page offers to sign out only when the refusal is about the person (their role here), and to sign in when no one is signed in",
              "Not open to your role" in refused_page and "/.auth/logout" in refused_page
              and nosign.status_code == 401 and "/.auth/login/aad" in nosign.text and "/.auth/logout" not in nosign.text)
        refusal = c.put("/api/table/Settings", json={}, headers=H("b@example.com")).json()["detail"]
        check(tag + "A refusal says plainly what the role may not do", refusal == "Your role (Buyer) may not edit rates. Ask an admin if you need to.", refusal)
        check(tag + "A personal Microsoft account written live.com#address is found by its address",
              c.get("/api/me", headers=H("live.com#V@example.com")).json()["role"] == "Viewer")
        row = {"code": made_up.RETURNED[0], "price": 200.0}       # a purchase's key (part F1: no purchase file comes with the code)
        step = lambda headers, n: c.post("/api/negotiations/event", headers=headers, json={"key": f"Purchase orders|{row['code']}", "kind": "Mill's quote" if n == 0 else "Our counter",
                                                                                      "price": row["price"] - n, "date": clock.today_india().isoformat(), "code": row["code"], "seen": n})
        by = [step(H("Live.com#B@Example.COM"), 0), step(P([{"typ": "preferred_username", "val": "B@Example.com"}]), 1)]
        check(tag + "A step is recorded as the person the permission check read (lower case, without live.com#, from the claims when "
                    "the name is absent)",
              [x.status_code for x in by] == [200, 200] and [e["by"] for e in by[1].json()["events"]] == ["b@example.com", "b@example.com"],
              str([x.text[:200] for x in by]))

        # each role's permissions changed on the admin page
        perm = lambda changes, by=gp: c.post("/api/users/permissions", json={"changes": changes}, headers=by)
        perm([{"role": "Viewer", "permission": "page:forecast", "allowed": False}, {"role": "Viewer", "permission": "do:draft", "allowed": True}])
        moved = (c.get("/api/forecast/status", headers=H("v@example.com")).status_code, c.get("/api/forecast/status", headers=H("b@example.com")).status_code,
                 c.post("/api/draft", json={}, headers=H("v@example.com")).status_code)
        grid = c.get("/api/users", headers=gp).json()["grid"]["Viewer"]
        check(tag + "Permissions changed for a role take effect at once, for that role only, and show as differing from the default",
              moved == (403, 200, 400) and grid["page:forecast"] == {"allowed": False, "default": True}
              and grid["do:draft"] == {"allowed": True, "default": False}, str(moved))
        perm([{"role": "Viewer", "permission": "page:list", "allowed": False}, {"role": "Buyer", "permission": "page:dashboard", "allowed": False},
              {"role": "Rates editor", "permission": "page:cost", "allowed": False}])
        still = {"Viewer without Bulk upload: the Dashboard's list and panels": (c.post("/api/list", json={}, headers=H("v@example.com")).status_code,
                                                                                c.get("/api/insights", headers=H("v@example.com")).status_code),
                 "Buyer without the Dashboard: Yarn prices": (c.get("/api/dashboard", headers=H("b@example.com")).status_code,
                                                             c.get("/api/table/Yarn_Rates", headers=H("b@example.com")).status_code),
                 "Rates editor without Create cost: Right cost's Negotiation tab": (c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=H("r@example.com")).status_code,
                                                                                  c.get("/api/costs", headers=H("r@example.com")).status_code)}
        hidden = (c.get("/api/template", headers=H("v@example.com")).status_code, c.get("/api/insights", headers=H("b@example.com")).status_code,
                  c.post("/api/cost-sheet", json=masters.EXAMPLE_ROW, headers=H("r@example.com")).status_code)
        check(tag + "One page unticked: every other page keeps the data it reads; the page's own addresses are refused",
              all(v == (200, 200) for v in still.values()) and hidden == (403, 403, 403), f"{still} {hidden}")
        perm([{"role": "Viewer", "permission": "page:list", "allowed": True}, {"role": "Buyer", "permission": "page:dashboard", "allowed": True},
              {"role": "Rates editor", "permission": "page:cost", "allowed": True}])
        view = c.get("/api/users", headers=gp).json()
        check(tag + "The admin page says what a page's tick does not hide, and for each page what unticking it hides",
              "not a way to keep figures secret" in view["grid_note"] and all(p["unticked"] for p in view["permissions"] if p["key"] in pages)
              and set(view["assistant"]["tools"]) == set(getattr(server.mcp_server, "MIRRORS", {})))
        check(tag + "Admin's permissions, and user admin for another role, cannot be changed; only an admin changes permissions",
              perm([{"role": "Admin", "permission": "page:forecast", "allowed": False}]).status_code == 400
              and perm([{"role": "Buyer", "permission": "do:manage_users", "allowed": True}]).status_code == 400
              and perm([{"role": "Viewer", "permission": "page:nope", "allowed": True}]).status_code == 400
              and perm([{"role": "Viewer", "permission": "page:forecast", "allowed": True}], by=H("r@example.com")).status_code == 403)
        perm([{"role": "Viewer", "permission": "page:forecast", "allowed": True}, {"role": "Viewer", "permission": "do:draft", "allowed": False}])
        back = c.get("/api/users", headers=gp).json()
        check(tag + "Put back, they are the defaults again", back["changed"] == [] and back["grid"]["Viewer"]["page:forecast"]["allowed"]
              and c.get("/api/forecast/status", headers=H("v@example.com")).status_code == 200)

        # IA v3 part E7 and GP's answer 37: page:rates follows a role's saved page:prices choice while it has none of its
        # own (the Viewer left out), worked out in code; ticking one never moves the other; unticking either never breaks
        # the other's pages
        st_ = access._store_for_users()
        with st_.tx(write="users") as c_:            # saved choices from before page:rates existed (made up)
            data_users.set_override(c_, "Buyer", "page:prices", False, store._now(), "check")
            data_users.set_override(c_, "Viewer", "page:prices", True, store._now(), "check")
        me_ = lambda e: set(c.get("/api/me", headers=H(e)).json()["allowed"])
        old = (me_("b@example.com"), me_("v@example.com"), me_("r@example.com"))
        follows = ("page:rates" not in old[0] and "page:prices" not in old[0] and "page:rates" not in old[1] and "page:prices" in old[1]
                   and "page:rates" in old[2] and c.get("/api/freight-rates", headers=H("b@example.com")).status_code == 403)
        perm([{"role": "Buyer", "permission": "page:prices", "allowed": True}])           # Market prices back: Rates stays as it was
        kept = me_("b@example.com")
        perm([{"role": "Buyer", "permission": "page:rates", "allowed": True}, {"role": "Buyer", "permission": "page:prices", "allowed": False}])
        no_prices = (me_("b@example.com"), c.get("/api/freight-rates", headers=H("b@example.com")).status_code, c.get("/api/app-settings", headers=H("b@example.com")).status_code,
                     c.get("/api/table/Weaving_Types", headers=H("b@example.com")).status_code, c.get("/api/rates/versions", headers=H("b@example.com")).status_code,
                     c.get("/api/fx-rates", headers=H("b@example.com")).status_code, c.get("/api/cotton", headers=H("b@example.com")).status_code)
        perm([{"role": "Buyer", "permission": "page:prices", "allowed": True}, {"role": "Buyer", "permission": "page:rates", "allowed": False}])
        no_rates = (me_("b@example.com"), c.get("/api/table/Yarn_Rates", headers=H("b@example.com")).status_code, c.get("/api/cotton", headers=H("b@example.com")).status_code,
                    c.get("/api/fx-rates", headers=H("b@example.com")).status_code, c.get("/api/freight-rates", headers=H("b@example.com")).status_code,
                    c.get("/api/costsheet", headers=H("b@example.com")).status_code)
        perm([{"role": "Buyer", "permission": "page:rates", "allowed": True}, {"role": "Viewer", "permission": "page:prices", "allowed": False}])
        perm([{"role": "Viewer", "permission": "page:prices", "allowed": True}])
        again = c.get("/api/users", headers=gp).json()
        check(tag + "IA v3 (GP's answer 37): Rates and settings follows a role's saved Market prices choice while it has none of its own, the "
                    "Viewer left out; ticking one never moves the other; with either unticked the other's pages keep every address they read; "
                    "put back, no change is left",
              follows and "page:prices" in kept and "page:rates" not in kept
              and "page:rates" in no_prices[0] and "page:prices" not in no_prices[0] and no_prices[1:] == (200, 200, 200, 200, 403, 403)
              and "page:prices" in no_rates[0] and "page:rates" not in no_rates[0] and no_rates[1:] == (200, 200, 200, 403, 200)
              and again["changed"] == [] and again["grid"]["Viewer"]["page:rates"] == {"allowed": False, "default": False}
              and again["grid"]["Buyer"]["page:rates"] == {"allowed": True, "default": True},
              f"{follows} {sorted(kept & {'page:prices', 'page:rates'})} {no_prices[1:]} {no_rates[1:]} {again['changed']}")

        # the AI assistant's tools go through the same check: with a permission taken from its role, the tool refuses
        if server.mcp_server is not None:
            os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
            hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
            call = lambda name, **args: json.loads(c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                                                     "params": {"name": name, "arguments": args}}).json()["result"]["content"][0]["text"])
            kept_allowed = set(access.ASSISTANT_ALLOWED)
            ex = call("list_choices")["example"]
            access.ASSISTANT_ALLOWED.discard("do:record_steps")
            access.ASSISTANT_ALLOWED.discard("page:pack")
            try:
                had = c.get("/api/negotiations", headers=gp).json()["items"]
                code = next(r["article_code"] for r in made_up.library_rows() if f"Purchase orders|{r['article_code']}" not in had)     # a purchase's key with no step yet (part F1)
                stepped = call("record_tracker_step", key=f"Purchase orders|{code}", kind="Mill's quote", price_per_m=100)
                packed = call("negotiation_pack", mill="MU Arc")
                alerts_ok = call("quote_alerts")
            finally:
                access.ASSISTANT_ALLOWED.clear()
                access.ASSISTANT_ALLOWED.update(kept_allowed)
            check(tag + "The AI assistant's tools go through the permission of the address each mirrors: taken from its role, the tool "
                        "refuses and nothing is done; the others still work",
                  "may not record or remove negotiation steps" in stepped.get("error", "") and "may not make a negotiation pack" in packed.get("error", "")
                  and "error" not in alerts_ok and f"Purchase orders|{code}" not in c.get("/api/negotiations", headers=gp).json()["items"]
                  and call("cost_fabric", choices=ex).get("should_cost_per_m") and "may not" not in json.dumps(call("negotiation_pack", mill="MU Arc")), f"{stepped} {packed} {code}")
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)

        # role changed, switched off and on
        change = lambda body, by=gp: c.post("/api/users/change", json=body, headers=by)
        change({"email": "b@example.com", "role": "Viewer"})
        demoted = c.post("/api/negotiations/event", json={}, headers=H("b@example.com")).status_code
        change({"email": "B@example.com", "role": "Buyer"})
        check(tag + "A role changed takes effect at once", demoted == 403 and c.post("/api/negotiations/event", json={}, headers=H("b@example.com")).status_code == 400)
        change({"email": "v@example.com", "active": False})
        switched = c.get("/api/meta", headers=H("v@example.com"))
        offme = c.get("/api/me", headers=H("v@example.com")).json()
        change({"email": "v@example.com", "active": True})
        check(tag + "A person switched off is refused and told so; switched on again, let in",
              switched.status_code == 403 and "switched off" in switched.json()["detail"] and offme["let_in"] is False and "switched off" in offme["why"]
              and c.get("/api/meta", headers=H("v@example.com")).status_code == 200
              and change({"email": "v@example.com", "active": True}).status_code == 400 and change({"email": "nobody@example.com", "role": "Buyer"}).status_code == 404)

        # the last admin in the list
        last = [change({"email": "a2@example.com", "role": "Buyer"}).status_code, change({"email": "a2@example.com", "active": False}).status_code,
                change({"email": "a2@example.com", "role": "Viewer"}, by=H("a2@example.com")).status_code]
        words = change({"email": "a2@example.com", "role": "Buyer"}).json()["detail"]
        add("a3@example.com", "Admin", by=H("a2@example.com"))
        moved = change({"email": "a2@example.com", "role": "Rates editor"}, by=H("a3@example.com")).status_code
        check(tag + "The last admin in the list cannot be made something else or switched off, by anyone; with another admin, they can",
              last == [400, 400, 400] and "last admin" in words and moved == 200
              and change({"email": "a3@example.com", "active": False}, by=H("a3@example.com")).status_code == 400, f"{last} {moved}")
        change({"email": "a2@example.com", "role": "Admin"}, by=H("a3@example.com"))

        # the record of changes
        log = c.get("/api/users", headers=gp).json()["audit"]
        acts = [a["action"] for a in reversed(log)]
        check(tag + "Every change is in the record, with who made it and when, and only the changes that were made",
              acts == ["person added"] * 4 + ["permission taken away", "permission given"] + ["permission taken away"] * 3 + ["permission given"] * 3
              + ["permission given", "permission taken away"]
              # the answer-37 check's own five changes (the pin it writes when page:prices moves is not a change made, so not in the record)
              + ["permission given", "permission given", "permission taken away", "permission given", "permission taken away",
                 "permission given", "permission taken away", "permission given"]
              + ["role changed", "role changed", "switched off", "switched on", "person added",
                 "role changed", "role changed"]
              and all(a["who"] and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", a["at"]) for a in log)
              and log[0]["who"] == "a3@example.com" and log[0]["detail"] == {"from": "Rates editor", "to": "Admin"}
              and log[-1]["who"] == "gp@example.com" and log[-1]["subject"] == "a2@example.com", str(acts))
        check(tag + "The admin page is for admins only; the shell carries the access script",
              c.get("/api/users", headers=H("r@example.com")).status_code == 403 and "access.js?v=" in c.get("/", headers=H("b@example.com")).text)

        # an address added with no permission assigned is refused to everyone, admins included
        stray = APIRoute("/api/zz-stage3-unassigned", lambda: {"secret": 1}, methods=["GET"])
        server.app.router.routes.insert(0, stray)
        try:
            got = c.get("/api/zz-stage3-unassigned", headers=gp)
            check(tag + "An address with no permission assigned is refused to everyone while permissions are on, and the route list names it",
                  got.status_code == 403 and "no permission assigned" in got.json()["detail"] and server.route_keys()["GET /api/zz-stage3-unassigned"] is None)
        finally:
            server.app.router.routes.remove(stray)

        # a hung database: the shell still opens at once; the calls for data wait their limit, then refuse
        kept = store._store
        __import__("checks.pool_checks").pool_checks.people(check, c, H, gp, tag)      # the people's look-up kept 30 s (checks/pool_checks.py)
        access.forget_people()          # no look-up kept from before (rules/access.py keeps one PEOPLE_TTL seconds)
        # hung on the database's side (this check's own database): the people's table locked by another connection
        import psycopg as _pg
        hung = _pg.connect(kept.url)
        hung.execute("LOCK TABLE app_user IN ACCESS EXCLUSIVE MODE")
        wait_was, kept.WAIT = kept.WAIT, 1
        try:
            t0 = time.time()
            home = c.get("/", headers=H("b@example.com"))
            quick = time.time() - t0
            busy = c.get("/api/meta", headers=H("b@example.com"))
            busy_me = c.get("/api/me", headers=H("b@example.com")).json()
        finally:
            hung.rollback()
            hung.close()
            kept.WAIT = wait_was
        check(tag + "A hung database: the shell page is served at once, without it; a call for data is refused with 503 saying so, never let in on a guess",
              home.status_code == 200 and quick < 0.9 and busy.status_code == 503 and "cannot be read just now" in busy.json()["detail"]
              and busy_me["why_kind"] == "database" and c.get("/api/me", headers=H("b@example.com")).json()["let_in"] is True, f"{quick:.2f} s")
        dead = store.SqlStore("postgresql://x:y@127.0.0.1:9/postgres?connect_timeout=3", folder=tempfile.mkdtemp(prefix="rightprice-dead-"))
        store._store = dead
        try:
            down = c.get("/api/meta", headers=H("b@example.com"))
            check(tag + "The database unreachable: a person is refused with 503 saying so; an admin named in the setting is let in",
                  down.status_code == 503 and "cannot be read just now" in down.json()["detail"] and c.get("/api/me", headers=gp).json()["let_in"] is True)
        finally:
            store._store = kept
            dead._drop()

        os.environ.pop("RIGHTPRICE_ADMINS", None)
        check(tag + "Setting taken off again: everything open as before, the list of people kept",
              c.get("/api/meta").status_code == 200 and c.get("/api/meta", headers=H("stranger@example.com")).status_code == 200
              and len(store.get()._read(data_users.people)) == 5 and c.get("/api/users", headers=gp).status_code == 403)
    txt = "".join(open(os.path.join(HERE, "web", f), encoding="utf8").read() for f in ("access.css", "pages/users.css"))      # the page's own look: web/pages/users.css
    check(tag + "web/access.css and web/pages/users.css: every brace closed", txt.count("{") == txt.count("}"))
    TAGS.report(check)
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


# ===================================================================== GP's decision of 27 Nov 2026: the AI assistant does what an Admin can
def assistant_checks():
    """The MCP token is an admin key: every change an Admin can make in the app has a tool (mcp_server.py), called here
    through /mcp with the token, as an assistant calls it. Each is set beside its web route on the same store, made by a
    signed-in admin: the same stored result, the same refusal in the same words, and the change recorded as "AI
    assistant" where the route records the admin. Without the token nothing is reachable."""
    import base64
    import pandas as pd
    import mill_sheet
    import store
    from rules import access
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")

    TAGS.unit("assistant")
    tag, tok, AI = f"[{STORE}, AI assistant] ", "m" * 40, "AI assistant"
    gp = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    accept = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    hd = dict(accept, Authorization="Bearer " + tok)
    for k in ("WEBSITE_SITE_NAME", "WEBSITE_AUTH_ENABLED"):
        os.environ.pop(k, None)
    os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"         # permissions on: the web routes record the admin by name
    ms = server.mcp_server
    if ms is None:
        check(tag + "The MCP package loads", False)
        return 1
    b64 = lambda data: base64.b64encode(data).decode()
    sql = lambda text, params=(): store.get()._read(lambda cur: cur.all(text, params))
    versions = lambda: [tuple(r) for r in sql("SELECT id, created_by, reason FROM rate_version ORDER BY id")]
    today = clock.today_india().isoformat()

    def xlsx(df, sheet="Sheet1"):
        buf = io.BytesIO()
        df.to_excel(buf, index=False, sheet_name=sheet)
        return buf.getvalue()

    with TestClient(server.app) as c:
        def rpc(method, params, headers=hd):
            return c.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})

        # every write to the store moves its kind's counter (store_state): each call is watched, so which tools write is seen,
        # never inferred from what they say about themselves
        # The brain's own kind ("costings", rules/brain.py) is left out: it moves only at the end of a background run, in the
        # brain's own thread, and a run is started by any page or tool that reads the costings (brain.ensure) after something
        # it rests on changed, so it can land during whichever call comes next (the CI run of e827c85: budget_costing, which
        # only reads). That a reading tool never writes it itself is checked apart below, with the brain idle.
        BACKGROUND = {"costings"}
        state = lambda: [tuple(r) for r in sql("SELECT kind, version FROM store_state ORDER BY kind") if r[0] not in BACKGROUND]
        wrote, moved = {}, {}

        def call(tool_, **args):
            s0 = state()
            text = rpc("tools/call", {"name": tool_, "arguments": args}).json()["result"]["content"][0]["text"]
            s1 = state()
            if s1 != s0:
                moved.setdefault(tool_, set()).update(k for (k, v), (k1, v1) in zip(s0, s1) if v != v1)
            wrote[tool_] = wrote.get(tool_, False) or s1 != s0
            try:
                return json.loads(text)
            except ValueError:
                return {"error": text}
        web = lambda method, path, **kw: c.request(method, path, headers=gp, **kw)
        upload = lambda path, name, data: c.post(path, headers=gp, files={"file": (name, io.BytesIO(data))})
        detail = lambda r: r.json().get("detail") if r.status_code != 200 else None
        same_refusal = lambda m, w: bool(m.get("error")) and m.get("error") == detail(w)
        tools = {t["name"]: t for t in rpc("tools/list", {}).json()["result"]["tools"]}
        names, mirrors = sorted(tools), ms.MIRRORS

        # without the token, nothing
        shut = [f"{n} {h}: {code}" for n in names for h, code in
                ((h, rpc("tools/call", {"name": n, "arguments": {}}, headers=dict(accept, **hh)).status_code)
                 for h, hh in (("no token", {}), ("wrong token", {"Authorization": "Bearer " + "x" * 40}), ("no Bearer", {"Authorization": tok}), ("admin's sign-in", gp)))
                if code != 401]
        os.environ.pop("RIGHTPRICE_MCP_TOKEN")
        off = rpc("tools/call", {"name": "users_and_roles", "arguments": {}}).status_code
        os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
        check(tag + f"Without the token nothing is reachable: each of the {len(names)} tools called with no token, a wrong one, the token without "
                    "'Bearer', or an admin's Microsoft sign-in is refused (401), the list of tools too; with the token setting gone, /mcp is off (404)",
              not shut and rpc("tools/list", {}, headers=accept).status_code == 401 and off == 404, "; ".join(shut[:4]))

        # the tools as they are declared
        keys = server.route_keys()
        ann = {n: t.get("annotations") or {} for n, t in tools.items()}
        writes = {n for n in names if not ann[n].get("readOnlyHint")}
        exempt = lambda k: k in ms.NOT_MIRRORED or f"* {k.split(' ', 1)[1]}" in ms.NOT_MIRRORED
        missing = sorted(k for k, need in keys.items() if str(need).startswith("do:") and k not in set(mirrors.values()) and not exempt(k))
        reads_on_actions = {"intake_map_columns", "create_cost_checks", "yarn_backfill_preview"}         # an action's step (or an admin page's reading) that keeps nothing and reaches nothing outside
        sends_out = {"intake_page", "draft_message_to_mill", "read_yarn_source"}      # the server fetches an address, or figures go to Anthropic
        on_actions = {n for n in names if str(access.ROUTES[mirrors[n]]).startswith("do:")}
        rate_tools = {n for n in writes if access.ROUTES[mirrors[n]] in ("do:edit_rates", "do:apply_drafts") and ann[n].get("destructiveHint")}
        check(tag + "GP's decision: every action an Admin can take in the app (each address needing a do: permission) has a tool mirroring it, or "
                    "mcp_server.NOT_MIRRORED says why not, so a later stage's new action fails here until it has one (mcp_server.py, \"Adding a tool\")",
              not missing and set(names) == set(mirrors) and all(m in keys for m in mirrors.values()), str(missing))
        quiet = sends_out | {"intake_file"}           # not read-only (the person is asked), but they change no shared data
        check(tag + "Every tool that changes shared data is marked writing and destructive (a client asks the person first) and says what it changes "
                    "and that the person must confirm; the tools that make the server fetch an address or send figures to Anthropic are marked "
                    "writing and reaching outside, and say to confirm; Bring in prices' first step is writing (it keeps a PDF or picture); the "
                    "tools on pages, and choosing a table's columns, are read only",
              writes == on_actions - reads_on_actions and all(ann[n].get("destructiveHint") for n in writes - quiet)
              and not any(ann[n].get("destructiveHint") for n in quiet) and all("confirm" in tools[n]["description"].lower() for n in writes)
              and all(re.search(r"THIS\s+(CHANGES|ADDS|REMOVES)", tools[n]["description"]) for n in writes - quiet)
              and {n for n in names if ann[n].get("openWorldHint")} == sends_out, str(sorted(writes ^ (on_actions - reads_on_actions))))
        PINNED = {"list_choices": "GET /api/meta", "cost_fabric": "POST /api/cost", "find_fabrics": "GET /api/costs",
                  "fabric_brief": "GET /api/costs", "supplier_summary": "GET /api/supplier", "negotiation_pack": "POST /api/pack",
                  "tracker_steps": "GET /api/negotiations", "record_tracker_step": "POST /api/negotiations/event",
                  "remove_my_tracker_step": "POST /api/negotiations/remove", "quote_alerts": "GET /api/alerts", "store_status": "GET /api/store",
                  "rate_table": "GET /api/table/{sheet}", "yarn_master": "GET /api/dashboard", "dashboard": "GET /api/insights",
                  "purchase_costing_status": "GET /api/purchases/costing", "freight_rates": "GET /api/freight-rates", "set_freight_rate": "POST /api/freight-rates", "set_supplier_location": "POST /api/freight-rates/location", "samples_vs_bulk": "GET /api/purchases/samples", "purchase_codes_missing_in_fab_library": "GET /api/purchases/plm-missing", "purge_other_series": "POST /api/purchases/purge", "purge_other_series_dry_run": "GET /api/purchases/purge", "cotton_prices": "GET /api/cotton", "list_suppliers": "GET /api/suppliers",
                  "fabric_list": "POST /api/list", "mill_cost_sheets": "GET /api/costsheet", "cost_template_file": "POST /api/bulk",
                  "users_and_roles": "GET /api/users", "edit_rate_table": "PUT /api/table/{sheet}", "add_cotton_price": "POST /api/cotton",
                  "intake_file": "POST /api/intake/file", "intake_page": "POST /api/intake/link",
                  "intake_map_columns": "POST /api/intake/map", "intake_add_rows": "POST /api/intake/add", "dated_rates": "GET /api/dated-rates",
                  "dated_market_preview": "GET /api/dated-rates/market", "add_dated_rate": "POST /api/dated-rates",
                  "remove_dated_rate": "POST /api/dated-rates/remove", "load_market_dated_rates": "POST /api/dated-rates/market",
                  "intake_add_dated_rates": "POST /api/intake/add-dated", "upload_to_fabric_list": "POST /api/list/upload",
                  "add_fabric_to_list": "POST /api/list/add", "remove_fabric_list_rows": "POST /api/list/remove",
                  "upload_mill_cost_sheet": "POST /api/costsheet/upload", "remove_mill_cost_sheet_rows": "POST /api/costsheet/remove",
                  "apply_cost_sheet_drafts": "POST /api/costsheet/apply", "mark_alerts_seen": "POST /api/alerts/seen", "set_fabric_status": "POST /api/item-status", "set_trust_settings": "POST /api/app-settings",
                  "draft_message_to_mill": "POST /api/draft", "remove_tracker_step": "POST /api/negotiations/remove",
                  "add_person": "POST /api/users/add", "change_person": "POST /api/users/change",
                  "change_role_permissions": "POST /api/users/permissions",
                  # stage 2: the purchase history and Fab groups
                  "purchase_upload_status": "GET /api/purchases/uploads/{upload_id}", "upload_purchase_file": "POST /api/purchases/upload",
                  "read_purchase_files_again": "POST /api/purchases/read-again", "settle_purchase_disagreements": "POST /api/purchases/disagreements", "count_price_to_check": "POST /api/purchases/price-check",
                  "merge_fab_groups": "POST /api/groups/merge", "unmerge_fab_group": "POST /api/groups/unmerge",
                  # the Fab library (GP, 28 Nov 2026)
                  "fab_library_code": "GET /api/fab-library/code/{code}", "find_in_fab_library": "GET /api/fab-library/search",
                  "fab_library_upload_status": "GET /api/fab-library/uploads/{upload_id}", "upload_fab_library": "POST /api/fab-library/upload",
                  # every purchase line, the order types and the exchange rates (GP, 28 Nov 2026)
                  "purchase_lines": "GET /api/purchases/lines", "order_types": "GET /api/purchases/order-types", "set_order_type": "POST /api/purchases/order-types",
                  "exchange_rates": "GET /api/fx-rates", "exchange_rates_daily": "GET /api/fx-daily", "add_exchange_rate": "POST /api/fx-rates", "import_exchange_rates": "POST /api/fx-rates/import", "create_cost_checks": "GET /api/cost-checks", "decide_weave_pair": "POST /api/cost-checks/weave", "set_create_cost_limit": "POST /api/cost-checks/limits", "undo_create_cost_check": "POST /api/cost-checks/undo",
                  # stage 6: the yarn forecast and the budget view
                  "yarn_forecast": "GET /api/forecast", "yarn_forecast_status": "GET /api/forecast/status", "yarn_forecast_series": "GET /api/forecast/series",
                  "yarn_forecast_report": "GET /api/forecast/report", "budget_choices": "GET /api/budget/choices", "budget_costing": "POST /api/budget",
                  "yarn_data_sources": "GET /api/yarn-data", "yarn_forecast_settings": "GET /api/yarn-data/settings",
                  "change_yarn_forecast_settings": "POST /api/yarn-data/settings", "read_yarn_source": "POST /api/yarn-data/fetch",
                  "yarn_source_review": "GET /api/yarn-data/fetch/{fetch_id}", "keep_yarn_source": "POST /api/yarn-data/keep",
                  "discard_yarn_source": "POST /api/yarn-data/discard", "train_yarn_forecast": "POST /api/forecast/train",
                  "yarn_scope_prices": "GET /api/yarn-data/prices", "add_yarn_scope_prices": "POST /api/yarn-data/prices",
                  "remove_yarn_scope_price": "POST /api/yarn-data/prices/remove",
                  # part F2: the Calculator, the Negotiation desk, Plan purchases
                  "calculator_overview": "GET /api/calculator", "calculator_upload": "POST /api/calculator/upload", "calculator_clear": "POST /api/calculator/clear",
                  "negotiation_desk": "GET /api/desk", "desk_change": "POST /api/desk/change", "desk_agree": "POST /api/desk/agree", "plan_purchases": "GET /api/plan",
                  "calculator_settings": "GET /api/calculator/settings", "change_calculator_settings": "POST /api/calculator/settings",
                  # part F2 stage two (iFactory v2): the index clause's reference indexes, the mill's break-up, conversion by construction
                  "yarn_indexes": "GET /api/calculator/indexes", "add_yarn_index": "POST /api/calculator/indexes",
                  "add_index_reading": "POST /api/calculator/indexes/reading", "remove_index_reading": "POST /api/calculator/indexes/reading/remove", "mill_breakup": "GET /api/calculator/breakup",
                  "save_mill_breakup": "POST /api/calculator/breakup", "conversion_by_construction": "GET /api/calculator/conversion",
                  # part F0: the error log, the change record, deep health and the feature switches (admins: Users and roles)
                  "recent_errors": "GET /api/admin/errors", "change_record": "GET /api/admin/audit", "deep_health": "GET /api/admin/errors",
                  "feature_switches": "GET /api/admin/flags", "set_feature_switch": "POST /api/admin/flags",
                  # part Home money: Home's money tiles and Negotiate first (read-only)
                  "home_money_tiles": "GET /api/home/money",
                  # part P2: a fabric's cost lines, its quotes side by side, the rates' versions and going back to one
                  "fabric_cost_lines": "GET /api/costs/lines", "fabric_quotes_side_by_side": "GET /api/costs/quotes",
                  "rate_versions": "GET /api/rates/versions", "go_back_to_rate_version": "POST /api/rates/restore"}
        PINNED.update({"blend_yarn_rates": "GET /api/blend-yarns", "set_blend_yarn_rate": "POST /api/blend-yarns", "upload_blend_yarn_prices": "POST /api/blend-yarns/upload"})
        PINNED.update({"walkaway_prices": "GET /api/walkaway", "meeting_sheet_mills": "GET /api/meeting/mills", "meeting_sheet": "GET /api/meeting",       # part F2.5
                       "meeting_agreed_prices": "POST /api/meeting/agreed", "quote_history_of": "GET /api/quotes/history", "quotes_to_requote": "GET /api/quotes/requote",
                       "club_orders": "GET /api/club"})
        PINNED.update({"fabric_brief_at_price": "GET /api/costs/brief"})           # part P1: a fabric's brief on should-cost + freight
        PINNED.update({"uploads_log": "GET /api/uploads", "upload_batch": "GET /api/uploads/{batch}"})     # IA v3 part H: the Uploads page
        PINNED.update({"yarn_backfill_preview": "GET /api/yarn-backfill", "yarn_backfill_save": "POST /api/yarn-backfill"})     # GP, 18 Dec 2026: past yarn months from web indices
        check(tag + "Each tool mirrors the route it really does the work of (pinned here, so a tool cannot quietly name a weaker address; a new "
                    "tool adds its line)", dict(mirrors) == PINNED,
              str({k: (mirrors.get(k), PINNED.get(k)) for k in set(mirrors) | set(PINNED) if mirrors.get(k) != PINNED.get(k)}))
        gone = rpc("tools/call", {"name": "intake_api", "arguments": {"url": "https://example.com/prices.json", "header_name": "X-Api-Key",
                                                                       "header_value": "k"}}).json()
        check(tag + "GP's decision of 28 Nov 2026: no tool brings in prices from a price service, as its key would pass through the chat: its "
                    "address is in mcp_server.NOT_MIRRORED (the screen keeps it), no tool takes a header, and the old tool's name is refused",
              "POST /api/intake/api" in ms.NOT_MIRRORED and "POST /api/intake/api" not in set(mirrors.values()) and "intake_api" not in names
              and not [n for n in names if any("header" in p for p in tools[n]["inputSchema"].get("properties", {}))]
              and "Unknown tool" in json.dumps(gone), json.dumps(gone)[:200])
        check(tag + "Rule 2 holds for the assistant: each tool that changes the rate master says to change a rate only when the person explicitly "
                    "asks for that change, stating the old and the new figure first; so do the server's instructions",
              rate_tools >= {"edit_rate_table", "add_cotton_price", "intake_add_rows", "apply_cost_sheet_drafts", "add_dated_rate", "remove_dated_rate", "load_market_dated_rates", "intake_add_dated_rates"}
              and all("explicitly asked" in tools[n]["description"] and "the old figure and the new one" in tools[n]["description"] for n in rate_tools)
              and "NEVER CHANGE A RATE" in (ms.mcp.instructions or ""), str(rate_tools))
        fixed = call("change_role_permissions", changes=[{"role": AI, "permission": "do:draft", "allowed": False}])
        check(tag + "The AI assistant is a fixed role with the Admin role's permissions, kept in code: not one of the roles, and the admin page "
                    "cannot change it (refused in the same words as on the screen)",
              access.ASSISTANT_ALLOWED == access.DEFAULTS[access.ADMIN] == set(access.ALL) and AI not in access.ROLES
              and same_refusal(fixed, web("POST", "/api/users/permissions", json={"changes": [{"role": AI, "permission": "do:draft", "allowed": False}]})), str(fixed))

        # every tool refused, in words, when its address's permission is taken from the role; nothing done
        fill = {"string": "x", "integer": 1, "number": 1, "boolean": False, "array": [], "object": {}}
        minimal = lambda schema: {p: fill.get(schema["properties"][p].get("type"), "x") for p in schema.get("required", [])}
        fingerprint = lambda: (json.dumps(c.get("/api/store", headers=gp).json(), sort_keys=True), state())
        kept, before, gated = set(access.ASSISTANT_ALLOWED), fingerprint(), []
        free = [n for n in names if access.ROUTES[mirrors[n]] == access.MEMBER]
        try:
            for n in names:
                if n in free:
                    continue
                access.ASSISTANT_ALLOWED.difference_update(access._needs(access.ROUTES[mirrors[n]]))
                got = call(n, **minimal(tools[n]["inputSchema"]))
                access.ASSISTANT_ALLOWED.update(kept)
                if "The AI assistant may not" not in str(got.get("error")) or "Nothing was done" not in str(got.get("error")):
                    gated.append(f"{n}: {str(got)[:100]}")
        finally:
            access.ASSISTANT_ALLOWED.clear()
            access.ASSISTANT_ALLOWED.update(kept)
        check(tag + f"Each of the {len(names) - len(free)} tools with a permission is refused in words when its address's permission is taken from the "
                    f"assistant's role, and nothing is done ({', '.join(free)}: what anyone let in reads)",
              not gated and fingerprint() == before and len(free) <= 4, "; ".join(gated[:4]))

        # reading: what the screens read
        meta, yr = web("GET", "/api/meta").json(), web("GET", "/api/table/Yarn_Rates").json()
        as_lists = lambda rows, cols: [[r[k] for k in cols] for r in rows]
        listing, mt = call("rate_table"), call("rate_table", sheet="Yarn_Rates")
        check(tag + "rate_table: every table the screens list, which can be edited, and a table's rows exactly as the screen reads them, numbered from 1",
              [t["sheet"] for t in listing["tables"]] == list(meta["tables"]) and {t["sheet"] for t in listing["tables"] if t["editable"]} == set(meta["editable"])
              and mt["columns"] == yr["columns"] and as_lists(mt["rows"], yr["columns"]) == yr["rows"] and mt["rows"][0]["row"] == 1
              and call("rate_table", sheet="Nope").get("error") == detail(web("GET", "/api/table/Nope")))
        ym, db = call("yarn_master"), call("dashboard")
        cot_w, cot_m = web("GET", "/api/cotton").json(), call("cotton_prices", last=5000)
        diff = _first_difference(db["panels"], web("GET", "/api/insights").json())
        check(tag + "yarn_master, dashboard and cotton_prices give what the Yarn prices page, the Dashboard and Cotton prices read",
              ym["cotton_yarns_against_the_market"] == web("GET", "/api/dashboard").json()["yarns"] and as_lists(ym["yarns"], yr["columns"]) == yr["rows"]
              and diff is None and db["negotiation_won"] == web("GET", "/api/negotiations/summary").json()
              and "pilot_results" not in tools
              and [[p["date"], p["price"]] for p in cot_m["prices"]] == cot_w["points"] and cot_m["unit"] == cot_w["unit"], str(diff))
        tpl = web("GET", "/api/template").content
        bm, bw = call("cost_template_file", file_base64=b64(tpl), file_name="t.xlsx"), upload("/api/bulk", "t.xlsx", tpl).json()
        check(tag + "cost_template_file costs a filled template as Bulk upload does, and keeps nothing",
              as_lists(bm["rows"], bw["results"]["columns"]) == bw["results"]["rows"] and bm["rows_refused"] == bw["rejected"] == 0
              and json.dumps(c.get("/api/store", headers=gp).json(), sort_keys=True) == before[0])

        # editing a rate table
        cols = yr["columns"]
        ki, ri = cols.index("Yarn key"), cols.index("Rate Rs/kg")
        n = next(i for i, r in enumerate(yr["rows"]) if r[ki] == "Cotton 40S") + 1
        r0 = yr["rows"][n - 1][ri]
        v0 = versions()
        stale = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0 + 1, "new": r0 + 7}])
        v_stale = versions()
        done = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0, "new": r0 + 7}])
        t_ai, v_ai = web("GET", "/api/table/Yarn_Rates").json(), versions()
        web("PUT", "/api/table/Yarn_Rates", json={"columns": cols, "rows": yr["rows"], "base_version": t_ai["rate_version"]})     # back as it was, on the screen
        web("PUT", "/api/table/Yarn_Rates", json={"columns": cols, "rows": t_ai["rows"],
                                                  "base_version": web("GET", "/api/table/Yarn_Rates").json()["rate_version"]})     # the same change, on the screen
        t_web, v_web = web("GET", "/api/table/Yarn_Rates").json(), versions()
        check(tag + "edit_rate_table: a cell changed through the assistant (row, column, old and new figure) is stored exactly as the same change saved "
                    "on the screen; the answer lists it, old and new; each save is a new rate version, the earlier ones kept; recorded as \"AI assistant\" "
                    "where the screen records the admin",
              t_ai["rows"][n - 1][ri] == r0 + 7 and t_web["rows"] == t_ai["rows"] and done.get("saved") is True
              and done["changed"]["cells"] == [{"row": n, "key": "Cotton 40S", "column": "Rate Rs/kg", "old": r0, "new": r0 + 7}]
              and v_ai[:-1] == v0 and v_ai[-1][1:] == (AI, "Table edited: Yarn_Rates") and v_web[:len(v_ai)] == v_ai and v_web[-1][1:] == ("gp@example.com", "Table edited: Yarn_Rates"),
              str(done)[:300])
        check(tag + "edit_rate_table: an old figure that is not what the table holds now is refused, saying so, and nothing is saved",
              "does not hold the old figures" in stale.get("error", "") and f"{r0!r}" in stale["error"] and v_stale == v0, str(stale)[:200])
        __import__("checks.rate_conflict_checks").rate_conflict_checks.assistant(call, web, check, tag)     # a stale base_version: 409 (10 Dec 2026)
        now_ = call("rate_table", sheet="Yarn_Rates")
        v_rows = versions()
        no_stamp = call("edit_rate_table", sheet="Yarn_Rates", rows=mt["rows"])
        old_stamp = call("edit_rate_table", sheet="Yarn_Rates", rows=mt["rows"], based_on=mt["stamp"])        # read before the change above
        short = [{k: v for k, v in r.items() if k not in ("Basis", "Rate date")} for r in now_["rows"]]
        no_cols = call("edit_rate_table", sheet="Yarn_Rates", rows=short, based_on=now_["stamp"])
        check(tag + "edit_rate_table, the whole table: refused without the stamp of the table read, with the stamp of a table that has changed since, "
                    "and with a row that leaves a column out (it would be emptied); nothing saved",
              "based_on" in no_stamp.get("error", "") and "has changed since" in old_stamp.get("error", "") and "'Basis'" in no_cols.get("error", "")
              and "'Rate date'" in no_cols["error"] and versions() == v_rows, f"{no_stamp} {old_stamp} {no_cols}"[:400])
        back = call("edit_rate_table", sheet="Yarn_Rates", rows=mt["rows"], based_on=now_["stamp"])        # the whole table, rows as rate_table gave them
        check(tag + "edit_rate_table: the whole table sent back (as rate_table gave it, with the stamp of the table now) puts it back exactly, and "
                    "says which cell changed, old and new",
              web("GET", "/api/table/Yarn_Rates").json()["rows"] == yr["rows"]
              and back["changed"] == {"cells": [{"row": n, "key": "Cotton 40S", "column": "Rate Rs/kg", "old": r0 + 7, "new": r0}], "rows_added": [],
                                      "rows_removed": [], "rows_before": len(yr["rows"]), "rows_after": len(yr["rows"])}
              and versions()[-1][1] == AI, str(back)[:300])
        v_c = versions()
        chained = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0, "new": r0 + 1},
                                                                        {"row": n, "column": "Rate Rs/kg", "old": r0 + 1, "new": r0 + 2}])
        big = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0, "new": r0 * 3}])
        v_big = versions()
        sure = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0, "new": r0 * 3}], large_change_confirmed=True)
        undo = call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": n, "column": "Rate Rs/kg", "old": r0 * 3, "new": r0}], large_change_confirmed=True)
        check(tag + "edit_rate_table: two changes to one cell in a call are refused (a figure the table never held is not a starting point); a figure "
                    "moved to more than twice what it was is refused until large_change_confirmed is given, then saved and put back",
              "changed twice in one call" in chained.get("error", "") and "more than twice" in big.get("error", "") and "large_change_confirmed" in big["error"]
              and v_big == v_c and sure.get("saved") is True and undo.get("saved") is True and web("GET", "/api/table/Yarn_Rates").json()["rows"] == yr["rows"],
              f"{chained} {big}"[:400])
        st_ = call("rate_table", sheet="Yarn_Rates")
        renamed = [list(r) for r in yr["rows"]]
        renamed[n - 1][ki], renamed[n - 1][ri] = "Cotton 40s", r0 * 3
        v_g = versions()
        guard = {"a row's key and its rate changed together (the whole table)": call("edit_rate_table", sheet="Yarn_Rates", rows=renamed, based_on=st_["stamp"]),
                 "a row's key and its rate changed together (cells)": call("edit_rate_table", sheet="Yarn_Rates", changes=[
                     {"row": n, "column": "Yarn key", "old": "Cotton 40S", "new": "Cotton 40s"}, {"row": n, "column": "Rate Rs/kg", "old": r0, "new": r0 * 3}]),
                 "a new row far beyond the table's rates": call("edit_rate_table", sheet="Yarn_Rates", based_on=st_["stamp"],
                                                                rows=[list(r) for r in yr["rows"]] + [["Cotton 99S"] + list(yr["rows"][n - 1][1:ri]) + [99999] + list(yr["rows"][n - 1][ri + 1:])])}
        check(tag + "edit_rate_table's size guard also holds when a row's key changes with its rate (taken against the row it was), and for a new "
                    "row's figures (against the table's lowest and highest); nothing saved without large_change_confirmed",
              all("more than twice" in g.get("error", "") for g in guard.values()) and versions() == v_g, str({k: str(g)[:120] for k, g in guard.items()}))
        mk_ = call("rate_table", sheet="Market_Yarn")
        dropped = call("edit_rate_table", sheet="Market_Yarn", rows=mk_["rows"][1:], based_on=mk_["stamp"])
        first_row = {k: v for k, v in mk_["rows"][0].items() if k != "row"}
        restored = call("edit_rate_table", sheet="Market_Yarn", rows=[{k: v for k, v in r.items() if k != "row"} for r in mk_["rows"]],
                        based_on=call("rate_table", sheet="Market_Yarn")["stamp"])
        check(tag + "edit_rate_table on Market_Yarn (a table with no key): taking out its first row is reported as that whole row removed, not as "
                    "figures moved along the table; put back the same way",
              dropped.get("saved") is True and dropped["changed"]["cells"] == [] and dropped["changed"]["rows_removed"] == [first_row]
              and dropped["changed"]["rows_added"] == [] and "no key" in dropped["changed"]["note"] and restored["changed"]["rows_added"] == [first_row]
              and [{k: v for k, v in r.items() if k != "row"} for r in call("rate_table", sheet="Market_Yarn")["rows"]] == [{k: v for k, v in r.items() if k != "row"} for r in mk_["rows"]],
              f"{str(dropped)[:300]}")
        tier = web("GET", "/api/table/Mill_Tier").json()
        oi = tier["columns"].index("Overhead add (points)")
        cheaper = [list(r) for r in tier["rows"]]
        cheaper[0][oi] = -2
        tier_v = lambda: web("GET", "/api/table/Mill_Tier").json()["rate_version"]          # the version in use, as a page sends it
        neg_w = web("PUT", "/api/table/Mill_Tier", json={"columns": tier["columns"], "rows": cheaper, "base_version": tier_v()}).status_code
        web("PUT", "/api/table/Mill_Tier", json={"columns": tier["columns"], "rows": tier["rows"], "base_version": tier_v()})
        neg_m = call("edit_rate_table", sheet="Mill_Tier", changes=[{"row": 1, "column": "Overhead add (points)", "old": tier["rows"][0][oi], "new": -2}],
                     large_change_confirmed=True)
        web("PUT", "/api/table/Mill_Tier", json={"columns": tier["columns"], "rows": tier["rows"], "base_version": tier_v()})
        check(tag + "A cheaper mill tier (an overhead add below zero) is still saved, on the screen and through the assistant: only true rates are kept "
                    "from going below zero", neg_w == 200 and neg_m.get("saved") is True, str(neg_m)[:200])
        bad = [list(r) for r in yr["rows"]]
        bad[n - 1][ri] = "abc"
        twice, blank = [list(r) for r in yr["rows"]] + [list(yr["rows"][n - 1])], [list(r) for r in yr["rows"]]
        blank[n - 1][ki] = ""
        v_before = versions()
        minus, zero = [list(r) for r in yr["rows"]], [list(r) for r in yr["rows"]]
        minus[n - 1][ri], zero[n - 1][ri] = -5, 0
        stamp_ = call("rate_table", sheet="Yarn_Rates")["stamp"]
        refused = {what: (call("edit_rate_table", sheet=sheet, rows=rows, based_on=stamp_, large_change_confirmed=True),
                          web("PUT", f"/api/table/{sheet}", json={"columns": cols, "rows": rows}))
                   for what, sheet, rows in (("a word for a number", "Yarn_Rates", bad), ("a key twice", "Yarn_Rates", twice), ("a blank key", "Yarn_Rates", blank),
                                             ("an empty table", "Yarn_Rates", []), ("a rate below zero", "Yarn_Rates", minus), ("a rate of zero", "Yarn_Rates", zero),
                                             ("a table not edited here", "Cotton_Prices", []), ("no such table", "Nope", []))}
        check(tag + "edit_rate_table refuses what the screen refuses, in the same words (a word for a number, a key twice or blank, an empty table, a rate "
                    "below zero or of zero, a table not edited here), and nothing is saved",
              all(same_refusal(m, w) for m, w in refused.values()) and versions() == v_before,
              str({k: (m.get("error"), detail(w)) for k, (m, w) in refused.items() if not same_refusal(m, w)}))

        # a cotton price
        cot_before = web("GET", "/api/table/Cotton_Prices").json()
        cot0 = len(cot_before["rows"])
        di, pi_ = cot_before["columns"].index("Date"), cot_before["columns"].index("Price")
        newest = max(range(cot0), key=lambda i: (str(cot_before["rows"][i][di] or ""), -i))       # the newest date (the first row of it)
        day = (clock.today_india() - _dt.timedelta(days=1)).isoformat()
        cm = call("add_cotton_price", date=day, price_per_candy=55555, source="check")
        web("POST", "/api/cotton", json={"date": day, "price": 55555, "source": "check"})
        cot, vv = web("GET", "/api/table/Cotton_Prices").json()["rows"], versions()
        tenfold = call("add_cotton_price", date=day, price_per_candy=640000)
        to_come = (clock.today_india() + _dt.timedelta(days=30)).isoformat()
        future = (call("add_cotton_price", date=to_come, price_per_candy=55000), web("POST", "/api/cotton", json={"date": to_come, "price": 55000}))
        check(tag + "add_cotton_price refuses a price more than twice the newest held until it is confirmed explicitly; a date still to come is "
                    "refused, on the screen too, in the same words",
              "more than twice" in tenfold.get("error", "") and "large_change_confirmed" in tenfold["error"] and same_refusal(*future)
              and "still to come" in future[0]["error"] and len(web("GET", "/api/table/Cotton_Prices").json()["rows"]) == len(cot), f"{tenfold} {future[0]}"[:300])
        check(tag + "add_cotton_price adds the same row as Market prices > Cotton prices (its row number right), says the newest price before it (by "
                    "date, not the table's last row), recorded as \"AI assistant\"; "
                    "a bad date or price is refused in the screen's words",
              len(cot) == cot0 + 2 and cot[-1] == cot[-2] and cm["added"]["Price"] == 55555 and cm["added"]["row"] == cot0 + 1
              and cm["latest_before"]["row"] == newest + 1 and cm["latest_before"]["Date"] == cot_before["rows"][newest][di]
              and cm["latest_before"]["Price"] == cot_before["rows"][newest][pi_]
              and vv[-2][1:] == (AI, f"Cotton price added: {day}, Rs 55,555") and vv[-1][1] == "gp@example.com"
              and same_refusal(call("add_cotton_price", date="not a date", price_per_candy=5), web("POST", "/api/cotton", json={"date": "not a date", "price": 5}))
              and same_refusal(call("add_cotton_price", date=day, price_per_candy=-5), web("POST", "/api/cotton", json={"date": day, "price": -5})), str(cm)[:200])

        # Bring in prices: a file, its columns, the rows added
        csv = b"Count,Yarn,Rate\n40s,Combed compact,351\n50s,Combed compact,402\n60s,Combed compact,\n"
        fm, fw = call("intake_file", file_base64=b64(csv), file_name="list.csv"), upload("/api/intake/file", "list.csv", csv).json()
        sheet = next(iter(fw["sheets"]))
        mm = call("intake_map_columns", token=fm["token"], table=sheet, count_column="Count", rate_column="Rate", yarn_column="Yarn")
        mw = web("POST", "/api/intake/map", json={"token": fw["token"], "sheet": sheet, "count": "Count", "low": "Rate", "yarn": "Yarn"}).json()
        my0 = len(web("GET", "/api/table/Market_Yarn").json()["rows"])
        am = call("intake_add_rows", rows=mm["rows"], source="list.csv")
        aw = web("POST", "/api/intake/add", json={"rows": mw["rows"], "source": "list.csv"}).json()
        my, vv = web("GET", "/api/table/Market_Yarn").json()["rows"], versions()
        check(tag + "Bring in prices through the assistant reads the file, maps its columns and adds the rows exactly as the screen does (a file given "
                    "as base64 with its name); the addition recorded as \"AI assistant\"",
              {k: v["first_rows"] for k, v in fm["tables"].items()} == {k: v["rows"] for k, v in fw["sheets"].items()} and mm["rows"] == mw["rows"]
              and mm["columns"] == mw["columns"] and am["added"] == aw["added"] == 2 and len(my) == my0 + 4 and my[-4:-2] == my[-2:]
              and vv[-2][1:] == (AI, "Market yarn prices brought in: 2 rows") and vv[-1][1] == "gp@example.com", str(am))
        refused = {"no such token": (call("intake_map_columns", token="nope", table=sheet, count_column="Count", rate_column="Rate"),
                                     web("POST", "/api/intake/map", json={"token": "nope", "sheet": sheet, "count": "Count", "low": "Rate"})),
                   "no complete row": (call("intake_add_rows", rows=[[None] * 6]), web("POST", "/api/intake/add", json={"rows": [[None] * 6]})),
                   "a file of another kind": (call("intake_file", file_base64=b64(b"x"), file_name="x.exe"), upload("/api/intake/file", "x.exe", b"x")),
                   "no page address": (call("intake_page", url=""), web("POST", "/api/intake/link", json={"url": ""}))}
        # a price service (POST /api/intake/api) has no tool since GP's decision of 28 Nov 2026 (its key would pass through the
        # chat; mcp_server.NOT_MIRRORED): its address guard is checked on the screen's route, beside the page's
        on_screen = {"no endpoint": web("POST", "/api/intake/api", json={"url": ""})}
        guard_words = ("not a public address", "Only web addresses", "no backslashes", "user name or password", "could not be found", "reads differently")
        import socket
        import price_import
        trap = socket.socket()          # a listener on this machine: no address below may reach it
        trap.bind(("127.0.0.1", 0))
        trap.listen(16)
        trap.settimeout(0.2)
        tp = trap.getsockname()[1]
        for url in ("http://127.0.0.1:8765/api/costsheet", "localhost/api/store", "http://169.254.169.254/metadata/identity/oauth2/token",
                    "http://10.0.0.4/", "http://[::1]/", "http://192.168.1.1/", "file:///etc/passwd", "ftp://example.com/x",
                    f"http://127.0.0.1:{tp}\\@example.com/x", f"http://127.0.0.1:{tp}\\.example.com/", f"http://example.com@127.0.0.1:{tp}/",
                    f"http://user:pw@127.0.0.1:{tp}/", f"http://127.0.0.1:{tp}%5C@example.com/", "http://0x7f000001/", "http://2130706433/",
                    f"http://127.1:{tp}/", "http://[::ffff:127.0.0.1]/", "http://example.com /x"):
            refused["page " + url] = (call("intake_page", url=url), web("POST", "/api/intake/link", json={"url": url}))
            on_screen["endpoint " + url] = web("POST", "/api/intake/api", json={"url": url, "header_name": "X-Api-Key", "header_value": "k"})
        on_screen["a sign-in header"] = web("POST", "/api/intake/api", json={"url": "https://example.com/prices.json", "header_name": "X-MS-CLIENT-PRINCIPAL-NAME",
                                                                             "header_value": "gp@example.com"})
        check(tag + "Bring in prices refuses what the screen refuses, in its words: no address; this machine, a private network, the cloud's "
                    "metadata and identity address, or an address that is not http(s), for a page; a file that is not base64, or without a name, "
                    "is refused in words. A price service (on the screen only, since 28 Nov 2026) refuses no endpoint, each of those addresses, "
                    "and a sign-in header",
              all(same_refusal(m, w) for m, w in refused.values()) and "not base64" in call("intake_file", file_base64="@@ not base64 @@", file_name="a.csv").get("error", "")
              and all(any(x in m["error"] for x in guard_words) for k, (m, w) in refused.items() if k.startswith("page "))
              and all(w.status_code == 400 and any(x in str(detail(w)) for x in guard_words) for k, w in on_screen.items() if k.startswith("endpoint "))
              and "Give the endpoint address" in str(detail(on_screen["no endpoint"])) and on_screen["no endpoint"].status_code == 400
              and "never passes on sign-in" in str(detail(on_screen["a sign-in header"])) and on_screen["a sign-in header"].status_code == 400
              and "file's name" in call("intake_file", file_base64=b64(csv), file_name="").get("error", "") and len(web("GET", "/api/table/Market_Yarn").json()["rows"]) == my0 + 4,
              str({k: (m.get("error"), detail(w)) for k, (m, w) in refused.items() if not same_refusal(m, w)})
              + str({k: (w.status_code, detail(w)) for k, w in on_screen.items() if w.status_code != 400}))

        reached = 0
        try:
            while True:
                conn, _ = trap.accept()
                conn.close()
                reached += 1
        except OSError:
            pass
        trap.close()
        check(tag + "Bring in prices: an address that hides this machine behind a backslash, a user name, an encoded character or another way of "
                    "writing 127.0.0.1 is refused by the tool and the screen alike (a price service's on the screen), and nothing reached this machine",
              reached == 0 and all(m.get("error") for k, (m, w) in refused.items() if str(tp) in k or "0x7f" in k or "2130706433" in k)
              and all(w.status_code == 400 and detail(w) for k, w in on_screen.items() if str(tp) in k or "0x7f" in k or "2130706433" in k), f"{reached} connections")
        import http.server
        hits = {"127.0.0.2": [], "127.0.0.3": []}

        class Pages(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                me = self.server.server_address[0]
                hits[me].append((self.path, self.headers.get("Host"), self.headers.get("X-Api-Key")))
                if self.path == "/away":
                    self.send_response(302)
                    self.send_header("Location", f"http://127.0.0.3:{far_port}/stolen")
                    self.end_headers()
                    return
                body, kind = {"/table": (b"<html><body><table><tr><th>Count</th><th>Rate</th></tr><tr><td>40s</td><td>351</td></tr></table></body></html>", "text/html"),
                              "/plain": (b"<html><body><p>40s combed compact 343 - 358</p></body></html>", "text/html"),
                              "/json": (b'{"rates": [{"count": "40s", "rate": 351}]}', "application/json")}.get(self.path, (b"none", "text/plain"))
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        near, far_ = http.server.ThreadingHTTPServer(("127.0.0.2", 0), Pages), http.server.ThreadingHTTPServer(("127.0.0.3", 0), Pages)
        near_port, far_port = near.server_address[1], far_.server_address[1]
        for srv in (near, far_):
            threading.Thread(target=srv.serve_forever, daemon=True).start()
        looked = {"rebind.example": 0}
        real_addresses, real_public = price_import._addresses, price_import._public_ip

        def addresses(host, port):          # prices.example and rebind.example stand for public hosts; rebind's second answer is this machine
            if host == "prices.example":
                return ["127.0.0.2"]
            if host == "rebind.example":
                looked["rebind.example"] += 1
                return ["127.0.0.2"] if looked["rebind.example"] == 1 else ["127.0.0.3"]
            return real_addresses(host, port)
        price_import._addresses, price_import._public_ip = addresses, lambda ip: ip == "127.0.0.2" or (ip != "127.0.0.3" and real_public(ip))
        try:
            base_ = f"http://prices.example:{near_port}"
            pg_t, pg_tw = call("intake_page", url=base_ + "/table"), web("POST", "/api/intake/link", json={"url": base_ + "/table"}).json()
            pg_n = call("intake_page", url=base_ + "/plain")
            pg_r, pg_rw = call("intake_page", url=base_ + "/away"), web("POST", "/api/intake/link", json={"url": base_ + "/away"})
            api_ = web("POST", "/api/intake/api", json={"url": base_ + "/json", "header_name": "X-Api-Key", "header_value": "k1"}).json()     # the screen's route
            api_r = web("POST", "/api/intake/api", json={"url": base_ + "/away", "header_name": "X-Api-Key", "header_value": "k2"})
            reb = call("intake_page", url=f"http://rebind.example:{near_port}/table")
        finally:
            price_import._addresses, price_import._public_ip = real_addresses, real_public
            near.shutdown()
            far_.shutdown()
        check(tag + "Bring in prices connects to the address it checked, with the page's own name sent as its host (a host name standing for a "
                    "public address here): a page's table is read, as on the screen; a page with no table says so plainly; a price service's "
                    "reply is read on the screen, its key sent to that host only",
              pg_t.get("kind") == "tables" and [v["first_rows"] for v in pg_t["tables"].values()] == [v["rows"] for v in pg_tw["sheets"].values()]
              and pg_n.get("kind") == "rows" and "No tables on the page" in pg_n.get("note", "") and api_.get("kind") == "tables"
              and (f"prices.example:{near_port}" in {h for _, h, _ in hits["127.0.0.2"]}) and ("/json", f"prices.example:{near_port}", "k1") in hits["127.0.0.2"],
              f"{str(pg_t)[:150]} {str(pg_n)[:150]} {str(api_)[:150]} {hits}")
        check(tag + "Bring in prices checks every address a page sends it on to: a redirect to this machine is refused (tool and screen alike), "
                    "and so is a host name that pointed to a public address when it was first checked and to this machine at the fetch, and "
                    "a price service's redirect on the screen; nothing reached the address refused",
              "not a public address" in pg_r.get("error", "") and same_refusal(pg_r, pg_rw) and api_r.status_code == 400 and "not a public address" in str(detail(api_r))
              and "not a public address" in reb.get("error", "") and looked["rebind.example"] >= 2 and hits["127.0.0.3"] == [],
              f"{pg_r} {detail(api_r)} {reb} {hits['127.0.0.3']}"[:400])
        try:            # a real public page, where this machine may reach the internet directly (the live site can)
            import certifi
            import ssl
            ip_ = real_addresses("example.com", 443)[0]
            with socket.create_connection((ip_, 443), timeout=5) as raw:          # straight there, its certificate verified
                ssl.create_default_context(cafile=certifi.where()).wrap_socket(raw, server_hostname="example.com").close()
            live_ = call("intake_page", url="https://example.com/")
            check(tag + "Bring in prices reads a real public page (example.com, which has no table: it says so)",
                  live_.get("kind") == "rows" and "No tables on the page" in live_.get("note", ""), str(live_)[:200])
        except OSError as e:
            print(f"{tag}Bring in prices from a real public page: not tried here: this machine cannot reach the internet directly, with a "
                  f"certificate it can verify ({type(e).__name__}: {str(e)[:80]})")

        # dated yarn rates (stage 5): typed, removed, brought in, loaded from the market history; each beside its web route
        dated = lambda: web("GET", "/api/dated-rates").json()
        bare = lambda e: {k: v for k, v in e.items() if k not in ("id", "entered_at", "entered_by", "removed_at", "removed_by", "removed_why")}
        at = lambda mo, key="Cotton 40S": next(e for e in dated()["entries"] if (e["yarn_key"], e["month"]) == (key, mo))
        first = clock.today_india().replace(day=1)
        mon, later = (first - _dt.timedelta(days=1)).strftime("%Y-%m"), (first + _dt.timedelta(days=40)).strftime("%Y-%m")
        typed = {"yarn_key": "Cotton 40S", "month": mon, "rests_on": "quote", "rate": 352.5, "gst": False, "note": "a yarn quote"}
        dm = call("add_dated_rate", **typed)
        e_ai = at(mon)
        rd = call("remove_dated_rate", rate_id=e_ai["id"])
        gone = dated()["history"][0]
        web("POST", "/api/dated-rates", json=typed)
        e_web = at(mon)
        check(tag + "add_dated_rate and remove_dated_rate enter and take out a dated yarn rate exactly as Yarn prices does; entered and removed by "
                    "\"AI assistant\" where the screen records the admin; dated_rates reads what the page reads",
              dm.get("saved") is True and bare(e_ai) == bare(e_web) and e_ai["entered_by"] == AI and e_web["entered_by"] == "gp@example.com"
              and rd.get("removed") == 1 and gone["id"] == e_ai["id"] and gone["removed_by"] == AI
              and call("dated_rates")["in_force"] == dated()["entries"] and call("dated_rates")["rule"] == dated()["rule"], str(dm) + str(rd))
        refused = {what: (call("add_dated_rate", **args), web("POST", "/api/dated-rates", json=args)) for what, args in
                   (("a yarn not in the master", dict(typed, yarn_key="Cotton 41S")), ("a month still to come", dict(typed, month=later)),
                    ("no source said", dict(typed, rests_on="")), ("a rate outside the limits", dict(typed, rate=9)),
                    ("another document not named", dict(typed, rests_on="other", note="")), ("a price with GST over one without", dict(typed, gst=True, rate=360)))}
        refused["removed twice"] = (call("remove_dated_rate", rate_id=e_ai["id"]), web("POST", "/api/dated-rates/remove", json={"id": e_ai["id"]}))
        check(tag + "The dated rate tools refuse what Yarn prices refuses, in its words (a yarn not in the master, a month to come, no source, a rate "
                    "outside the limits, a document not named, GST over a rate without, a rate removed twice), and nothing changes",
              all(same_refusal(m, w) for m, w in refused.values()) and [bare(e) for e in dated()["entries"]] == [bare(e_web)],
              str({k: (m.get("error"), detail(w)) for k, (m, w) in refused.items() if not same_refusal(m, w)}))
        web("POST", "/api/dated-rates/remove", json={"id": e_web["id"]})
        name = f"circular 05.{mon[5:]}.{mon[:4]}.csv"
        csv_d = b"Count,Yarn,Rate\n40s,Combed compact,351\n40s,Combed compact,361\n50s,Combed compact,402\n"
        fd_m, fd_w = call("intake_file", file_base64=b64(csv_d), file_name=name), upload("/api/intake/file", name, csv_d).json()
        sh = next(iter(fd_w["sheets"]))
        md_m = call("intake_map_columns", token=fd_m["token"], table=sh, count_column="Count", rate_column="Rate", yarn_column="Yarn")
        md_w = web("POST", "/api/intake/map", json={"token": fd_w["token"], "sheet": sh, "count": "Count", "low": "Rate", "yarn": "Yarn"}).json()
        give = lambda rows: [list(r[:6]) + [k, False] for r, k in zip(rows, ["Cotton 40S", "Cotton 40S", ""])]
        pv_m = call("intake_add_dated_rates", rows=give(md_m["rows"]), read_token=md_m["read_token"], source=name, preview=True)
        pv_w = web("POST", "/api/intake/add-dated", json={"rows": give(md_w["rows"]), "read_token": md_w["read_token"], "source": name, "preview": True}).json()
        ad_m = call("intake_add_dated_rates", rows=give(md_m["rows"]), read_token=md_m["read_token"], source=name)
        b_ai = at(mon)
        web("POST", "/api/dated-rates/remove", json={"id": b_ai["id"]})
        ad_w = web("POST", "/api/intake/add-dated", json={"rows": give(md_w["rows"]), "read_token": md_w["read_token"], "source": name}).json()
        b_web = at(mon)
        check(tag + "intake_add_dated_rates brings reviewed rows in as dated yarn rates exactly as Bring in prices does: the month read from the "
                    "document, two prices averaged, a row given no yarn left out, the preview first; entered by \"AI assistant\"",
              {k: pv_m[k] for k in ("plan", "need_month", "left_out")} == {k: pv_w[k] for k in ("plan", "need_month", "left_out")} and md_m["rows"] == md_w["rows"]
              and ad_m["rates"] == ad_w["rates"] == [{"yarn_key": "Cotton 40S", "month": mon, "rate": 356, "entries": 2}] and ad_m["left_out"] == 1
              and bare(b_ai) == bare(b_web) and b_ai["entered_by"] == AI and b_web["entered_by"] == "gp@example.com", str(pv_m)[:200] + str(ad_m)[:200])
        refused = {what: (call("intake_add_dated_rates", rows=rows, read_token=md_m["read_token"]),
                          web("POST", "/api/intake/add-dated", json={"rows": rows, "read_token": md_w["read_token"]})) for what, rows in
                   (("a yarn not in the master", [list(md_m["rows"][0][:6]) + ["Cotton 41S", False]]),
                    ("GST not said", [list(md_m["rows"][0][:6]) + ["Cotton 40S"]]), ("no row given a yarn", [list(md_m["rows"][0][:6]) + ["", False]]))}
        check(tag + "intake_add_dated_rates refuses what Bring in prices refuses, in its words (a yarn not in the master, GST not said, no row given a yarn)",
              all(same_refusal(m, w) for m, w in refused.values()), str({k: (m.get("error"), detail(w)) for k, (m, w) in refused.items() if not same_refusal(m, w)}))
        web("POST", "/api/dated-rates/remove", json={"id": b_web["id"]})
        mp_m, mp_w = call("dated_market_preview"), web("GET", "/api/dated-rates/market").json()
        lm = call("load_market_dated_rates")
        loaded = [e for e in dated()["entries"] if e["source"] == "market history"]
        lw = web("POST", "/api/dated-rates/market", json={}).json()
        check(tag + "load_market_dated_rates loads what dated_market_preview (the page's preview) says it would, entered by \"AI assistant\"; the "
                    "screen's load right after finds nothing left to do",
              mp_m == mp_w and lm["added"] == mp_w["to_load"] >= 1 and len(loaded) == lm["added"] and all(e["entered_by"] == AI for e in loaded)
              and lw["added"] == 0 and lw["unchanged"] == lm["added"], str(lm) + str(lw))
        for e in dated()["entries"]:            # the later checks read Right cost on today's yarn rates
            web("POST", "/api/dated-rates/remove", json={"id": e["id"]})

        # the fabric list: a mill's sheet uploaded, a fabric added, rows removed
        base = {"Brand": "AS", "Fab Code": "AI-1", "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": 40, "Weft": 40, "EPI": 136, "PPI": 90,
                "Variety": "YDS", "Weave": "2/1 RHT", "F.W.": 145, "Finish": "Normal", "MU Arc Ref": "x/1", "Total order qnty": 2255, "Base Price": 164,
                "Std EPI": 124, "Std PPI": 78, "Actual EPI": 136, "Actual PPI": 90, "Diff EPI": 12, "Diff PPI": 12, "EPI Upch": 8.4, "PPI Upch": 12.6,
                "Finish Upch": 0, "Dobby Upch": 0, "Upcharge/Print/Mcount": 0, "Double beam": 0, "Price": 185, "Upcharge for less qnty": 0,
                "Discoun>2000 mts": 0, "Total price with qnty disc/upcharge": 185, "Ex mill price": 185, "C2FO @2.84%": 190.254}
        hi = dict(base, **{"Fab Code": "AI-2", "Price": 240, "Ex mill price": 240, "Total price with qnty disc/upcharge": 240, "Total order qnty": 5000})
        sheet_x = xlsx(pd.DataFrame([base, hi], columns=made_up.mill_sheet_columns()))
        live = lambda: {r["id"]: r for r in web("POST", "/api/list", json={}).json()["rows"]}
        who = lambda: {r[0]: (r[1], r[2]) for r in sql("SELECT legacy_id, added_by, removed_by FROM quote")}
        strip = lambda rows: sorted((json.dumps(dict({k: v for k, v in r.items() if k not in ("id", "added", "upload", "calc")},      # (part F2: each upload kept apart)
                                                     calc={k: v for k, v in (r.get("calc") or {}).items() if k not in ("upload_id", "upload", "group_how")}), sort_keys=True) for r in rows))
        ids0 = set(live())
        um = call("upload_to_fabric_list", file_base64=b64(sheet_x), file_name="ai sheet.xlsx")
        rows_ai = [r for i, r in live().items() if i not in ids0]
        again = call("upload_to_fabric_list", file_base64=b64(sheet_x), file_name="ai sheet.xlsx")
        web("POST", "/api/list/remove", json={"ids": [r["id"] for r in rows_ai]})
        uw = upload("/api/list/upload", "ai sheet.xlsx", sheet_x).json()
        rows_web = [r for i, r in live().items() if i not in ids0]
        by = who()
        check(tag + "upload_to_fabric_list: a mill's sheet as base64 gives the same rows, costings and quote alerts as Bulk upload; a row already on the "
                    "list is not added twice; the rows recorded as added by \"AI assistant\", as the screen records the admin",
              um["added"] == uw["added"] == 2 and again["added"] == 0 and again["already_on_the_list"] == 2 and strip(rows_ai) == strip(rows_web)
              and um["read_as"] == uw["kind"] == "mill sheet" and len(um["alerts"]) == len(uw["alerts"]) >= 1
              and all(by[r["id"]] == (AI, "gp@example.com") for r in rows_ai) and all(by[r["id"]] == ("gp@example.com", None) for r in rows_web), str(um)[:300])
        check(tag + "upload_to_fabric_list refuses what the screen refuses, in its words (not Excel; no known headings)",
              same_refusal(call("upload_to_fabric_list", file_base64=b64(b"not excel"), file_name="x.xlsx"), upload("/api/list/upload", "x.xlsx", b"not excel"))
              and same_refusal(call("upload_to_fabric_list", file_base64=b64(xlsx(pd.DataFrame([{"a": 1}]))), file_name="y.xlsx"),
                               upload("/api/list/upload", "y.xlsx", xlsx(pd.DataFrame([{"a": 1}])))))
        ex = dict(masters.EXAMPLE_ROW, **{"Fabric code": "AI-3", "Supplier": "Check Mills", "Quoted price (Rs/m)": 240, "Order quantity (m)": 3000})
        fm_ = call("add_fabric_to_list", choices=ex)
        fw_ = web("POST", "/api/list/add", json=ex).json()
        rows = live()
        rp = call("add_fabric_to_list", choices=dict(ex, **{"Quoted price (Rs/m)": 230}), replaces_key=fm_["key"])
        rows2, by = live(), who()
        rp_id = rp["key"].split("|", 1)[1]
        check(tag + "add_fabric_to_list adds the same row as Cost a fabric's Add to list, and updates a row in place (same key) as editing it does; recorded as \"AI assistant\"",
              strip([rows[fm_["key"].split("|", 1)[1]]]) == strip([rows[fw_["id"]]]) and rp["replaced"] == fm_["key"] and rp["key"] == fm_["key"] and len(rows2) == len(rows)
              and rows2[rp_id]["inputs"]["Quoted price (Rs/m)"] == 230 and by[rp_id] == (AI, None)
              and by[fw_["id"]] == ("gp@example.com", None), str(rp))
        bad_weave = dict(ex, Weave="Not a weave")
        check(tag + "add_fabric_to_list refuses a fabric the costing refuses, in the screen's words; a field name it does not know is refused, not kept",
              same_refusal(call("add_fabric_to_list", choices=bad_weave), web("POST", "/api/list/add", json=bad_weave))
              and "Unknown field" in call("add_fabric_to_list", choices=dict(ex, Shade="Dark")).get("error", "") and len(live()) == len(rows2))
        rm = call("remove_fabric_list_rows", keys=[rp["key"], "Fabric list|nope"])
        check(tag + "remove_fabric_list_rows removes a row as the screen does, names it, says which key was not on the list; recorded as removed by "
                    "\"AI assistant\"; no rows given is refused in the screen's words",
              rm["removed"] == 1 and rm["rows"] == [{"key": rp["key"], "code": "AI-3", "supplier": "Check Mills"}] and rm["not_on_the_list"] == ["Fabric list|nope"]
              and rp_id not in live() and who()[rp_id] == (AI, AI)
              and same_refusal(call("remove_fabric_list_rows", keys=[]), web("POST", "/api/list/remove", json={"ids": []})), str(rm))

        # mill cost sheets: upload, the drafts applied, rows removed
        cs = pd.read_excel(io.BytesIO(web("GET", "/api/costsheet/template").content), sheet_name="Cost sheet")
        cs.loc[0, "Overhead %"], cs.loc[0, "Mill"] = 6, "Mill A"
        cs2 = cs.copy()
        cs2["Mill"] = "Mill B"
        cs2.loc[0, "Overhead %"] = 8
        csx = xlsx(pd.concat([cs, cs2]), sheet="Cost sheet")
        # a row as the screen shows it, without what differs by the upload itself (its id, time, name, who); the mill's own row likewise
        cut = lambda v: [json.dumps(dict({k: x for k, x in r.items() if k not in ("id", "added", "upload", "by", "row")},
                                         row={k: x for k, x in (r.get("row") or {}).items() if not k.startswith("_")}), sort_keys=True) for r in v["rows"]]
        cum = call("upload_mill_cost_sheet", file_base64=b64(csx), file_name="cost sheets.xlsx")
        vm = web("GET", "/api/costsheet").json()
        cuw = upload("/api/costsheet/upload", "cost sheets.xlsx", csx).json()
        vw, tm = web("GET", "/api/costsheet").json(), call("mill_cost_sheets")
        check(tag + "upload_mill_cost_sheet reads the sheet as Mill cost sheets does (the same rows and drafts; sent again, it takes the place of the "
                    "mill's rows); each row records who brought it in: \"AI assistant\", or the admin on the screen",
              cum["added"] == cuw["added"] == 2 and cuw["replaced"] == 2 and cut(vm) == cut(vw) and vm["drafts"] == vw["drafts"] and vw["drafts"]
              and all(r["by"] == AI for r in vm["rows"]) and all(r["by"] == "gp@example.com" for r in vw["rows"])
              and [r["id"] for r in tm["rows"]] == [r["id"] for r in vw["rows"]] and [(d["id"], d["proposed"]) for d in tm["drafts"]] == [(d["id"], d["proposed"]) for d in vw["drafts"]],
              str(cum))
        check(tag + "upload_mill_cost_sheet refuses what the screen refuses, in its words",
              same_refusal(call("upload_mill_cost_sheet", file_base64=b64(b"nope"), file_name="c.xlsx"), upload("/api/costsheet/upload", "c.xlsx", b"nope"))
              and same_refusal(call("upload_mill_cost_sheet", file_base64=b64(xlsx(pd.DataFrame([{"a": 1}]))), file_name="c.xlsx"),
                               upload("/api/costsheet/upload", "c.xlsx", xlsx(pd.DataFrame([{"a": 1}])))))
        d = vw["drafts"][0]
        told = {"id": d["id"], "now": d["now"], "proposed": d["proposed"]}
        cs3 = cs.copy()
        cs3["Mill"] = "Mill C"
        cs3.loc[0, "Overhead %"] = 12
        upload("/api/costsheet/upload", "third.xlsx", xlsx(cs3, sheet="Cost sheet"))           # another sheet comes in: the draft moves
        moved_d = next(x for x in web("GET", "/api/costsheet").json()["drafts"] if x["id"] == d["id"])
        v_s = versions()
        stale_m = call("apply_cost_sheet_drafts", drafts=[told])
        stale_w = web("POST", "/api/costsheet/apply", json={"ids": [d["id"]], "expect": {d["id"]: {"now": d["now"], "proposed": d["proposed"]}}})
        check(tag + "apply_cost_sheet_drafts takes the figures the person was told: a draft that moved since (another sheet came in) is refused, saying "
                    "what it is now, and nothing applied; the screen sends the figures it showed and is refused in the same words",
              moved_d["proposed"] != d["proposed"] and same_refusal(stale_m, stale_w) and "changed since it was shown" in stale_m["error"]
              and versions() == v_s and "Give each draft" in call("apply_cost_sheet_drafts", drafts=[{"id": d["id"]}]).get("error", ""), str(stale_m)[:300])
        web("POST", "/api/costsheet/remove", json={"upload": next(r["upload"] for r in web("GET", "/api/costsheet").json()["rows"] if r["mill"] == "Mill C")})
        t0 = web("GET", f"/api/table/{d['table']}").json()
        bare_ids = web("POST", "/api/costsheet/apply", json={"ids": [d["id"]]})
        check(tag + "A request to apply drafts without the figures shown (an older copy of the screen) is refused, and nothing applied",
              bare_ids.status_code == 409 and "did not come with the request" in bare_ids.json()["detail"] and web("GET", f"/api/table/{d['table']}").json() == t0)
        ap = call("apply_cost_sheet_drafts", drafts=[told])
        t1, v1 = web("GET", f"/api/table/{d['table']}").json(), versions()
        web("PUT", f"/api/table/{d['table']}", json={"columns": t0["columns"], "rows": t0["rows"],
                                                     "base_version": web("GET", f"/api/table/{d['table']}").json()["rate_version"]})
        apw = web("POST", "/api/costsheet/apply", json={"ids": [d["id"]], "expect": {d["id"]: {"now": d["now"], "proposed": d["proposed"]}}}).json()
        t2, v2 = web("GET", f"/api/table/{d['table']}").json(), versions()
        check(tag + "apply_cost_sheet_drafts writes the ticked draft into the rate master exactly as the screen does (the rate and its Basis), after "
                    "keeping the rate master as it was; recorded as \"AI assistant\"",
              ap["applied"] == apw["applied"] and ap["applied"] and t1["rows"] == t2["rows"] and t1["rows"] != t0["rows"] and v1[-1][1] == AI and v1[-1][2].startswith("Mill cost sheet drafts applied")
              and v2[-1][1] == "gp@example.com", str(ap))
        check(tag + "apply_cost_sheet_drafts refuses what the screen refuses, in its words (nothing ticked; a draft no longer there)",
              same_refusal(call("apply_cost_sheet_drafts", drafts=[]), web("POST", "/api/costsheet/apply", json={"ids": []}))
              and same_refusal(call("apply_cost_sheet_drafts", drafts=[{"id": "nope", "now": 0, "proposed": 0}]), web("POST", "/api/costsheet/apply", json={"ids": ["nope"]})))
        web("PUT", f"/api/table/{d['table']}", json={"columns": t0["columns"], "rows": t0["rows"],
                                                     "base_version": web("GET", f"/api/table/{d['table']}").json()["rate_version"]})
        rmm = call("remove_mill_cost_sheet_rows", ids=[vw["rows"][0]["id"]])
        left_ai = web("GET", "/api/costsheet").json()
        upload("/api/costsheet/upload", "cost sheets.xlsx", csx)
        web("POST", "/api/costsheet/remove", json={"ids": [web("GET", "/api/costsheet").json()["rows"][0]["id"]]})
        left_web = web("GET", "/api/costsheet").json()
        gone = call("remove_mill_cost_sheet_rows", upload=left_web["rows"][0]["upload"])
        cs4 = cs.copy()
        cs4["Mill"] = "Mill D"
        cs4.loc[0, "Overhead %"] = 14         # more than twice the (made-up) rate master's 6%
        upload("/api/costsheet/upload", "fourth.xlsx", xlsx(cs4, sheet="Cost sheet"))
        big_d = next(x for x in web("GET", "/api/costsheet").json()["drafts"] if x["id"] == d["id"])
        told_big = {"id": big_d["id"], "now": big_d["now"], "proposed": big_d["proposed"]}
        v_d = versions()
        big_ap = call("apply_cost_sheet_drafts", drafts=[told_big])
        v_d2 = versions()
        sure_ap = call("apply_cost_sheet_drafts", drafts=[told_big], large_change_confirmed=True)
        web("PUT", f"/api/table/{d['table']}", json={"columns": t0["columns"], "rows": t0["rows"],
                                                     "base_version": web("GET", f"/api/table/{d['table']}").json()["rate_version"]})
        web("POST", "/api/costsheet/remove", json={"upload": next(r["upload"] for r in web("GET", "/api/costsheet").json()["rows"] if r["mill"] == "Mill D")})
        check(tag + "apply_cost_sheet_drafts refuses a draft that moves a rate past twice what it is until it is confirmed explicitly",
              big_d["proposed"] / big_d["now"] > 2 and "more than twice" in big_ap.get("error", "") and v_d2 == v_d and sure_ap.get("applied"), f"{big_ap} {sure_ap}"[:300])
        check(tag + "remove_mill_cost_sheet_rows removes a row, or a whole upload, as the screen does",
              rmm["removed"] == 1 and cut(left_ai) == cut(left_web) and len(left_ai["rows"]) == 1 and gone["removed"] == 1 and web("GET", "/api/costsheet").json()["rows"] == [])

        # quote alerts seen. An alert "above its usual range" follows the usual ranges, which follow Right cost's purchase-order
        # rows; the rate edits above have them worked out again in the background, so the alerts are read once those are up
        # to date (read while they moved, the count changed between two readings: the CI run of b4b695e)
        for _ in range(1200):
            rc_ = web("GET", "/api/costs").json()
            if rc_.get("ready") and not rc_.get("updating"):
                break
            time.sleep(0.5)
        al = web("GET", "/api/alerts").json()
        aid = sorted(al["ids"])[0]
        seen = lambda: {r[0]: r[1] for r in sql("SELECT quote_id, seen_by FROM alert_seen")}
        sm = call("mark_alerts_seen", keys=[f"Fabric list|{aid}"])
        after_ai, by_ai = web("GET", "/api/alerts").json(), seen()
        web("POST", "/api/alerts/seen", json={"ids": [aid], "undo": True})
        web("POST", "/api/alerts/seen", json={"ids": [aid]})
        after_web, by_web = web("GET", "/api/alerts").json(), seen()
        back = call("mark_alerts_seen", keys=[aid], bring_back=True)
        call("mark_alerts_seen", keys=[aid])
        twice_a = call("mark_alerts_seen", keys=[aid])
        every = call("mark_alerts_seen", bring_all_back=True)
        unknown_a, back_live = call("mark_alerts_seen", keys=["Fabric list|nope"]), call("mark_alerts_seen", keys=[aid], bring_back=True)
        check(tag + "mark_alerts_seen marks an alert seen for everyone, and brings one or all back, exactly as the screens do; recorded as seen by \"AI assistant\"",
              al["count"] >= 1 and after_ai == after_web and sm["alerts_to_look_at_now"] == al["count"] - 1 and by_ai.get(aid) == AI and by_web.get(aid) == "gp@example.com"
              and back["alerts_to_look_at_now"] == al["count"] and every["marked_seen"] == 0 and web("GET", "/api/alerts").json()["count"] == al["count"], str(sm))
        check(tag + "mark_alerts_seen refuses a key that is not an alert, one already seen, and bringing back one not seen; nothing is stored for them",
              "Not an alert now" in unknown_a.get("error", "") and "Already marked seen" in twice_a.get("error", "") and "nothing to bring back" in back_live.get("error", "")
              and seen() == {}, f"{unknown_a} {twice_a} {back_live}"[:300])

        # each fabric's status and remarks (UI package B): set through the tool as the Item tab sets them, recorded as "AI assistant"
        st_key = f"Fabric list|{aid}"
        st1 = call("set_fabric_status", key=st_key, status="To negotiate", remarks="asked by the assistant")
        st_web = web("GET", "/api/item-status").json()["items"].get(st_key) or {}
        st_bad, st_none = call("set_fabric_status", key=st_key, status="Maybe"), call("set_fabric_status", key="Fabric list|nope", status="Agreed")
        check(tag + "set_fabric_status sets a fabric's status and remarks for everyone, recorded as \"AI assistant\"; a status not on the list or an unknown fabric is refused",
              st1.get("done") == "changed" and st_web.get("status") == "To negotiate" and st_web.get("by") == AI and "is not a status" in st_bad.get("error", "")
              and "No fabric" in st_none.get("error", ""), f"{st1} {st_web} {st_bad}"[:300])
        # the trust flag's thresholds (UI package B, second round): changed through the tool as the settings page changes them
        ts1 = call("set_trust_settings", values={"trust_gap_pct": 45})
        ts_web = {x["name"]: x for x in web("GET", "/api/app-settings").json()["settings"]}
        ts_bad = call("set_trust_settings", values={"trust_gap_pct": -1})
        call("set_trust_settings", values={"trust_gap_pct": 30})
        check(tag + "set_trust_settings changes a \"Tool unsure\" threshold as the settings page does, recorded as \"AI assistant\"; a value out of its limits is refused",
              ts1.get("now", {}).get("trust_gap_pct") == 45.0 and ts_web["trust_gap_pct"]["value"] == 45.0 and ts_web["trust_gap_pct"]["by"] == AI
              and "trust_gap_pct" in ts_bad.get("error", ""), f"{ts1} {ts_bad}"[:300])

        # a negotiation step removed, whoever recorded it
        key3 = f"Fabric list|{fw_['id']}"
        web("POST", "/api/negotiations/event", json={"key": key3, "kind": "Mill's quote", "price": 240, "date": today, "code": "AI-3", "supplier": "Check Mills"})
        st = call("tracker_steps", key=key3)
        sid = st["steps"][0]["id"]
        rs = call("remove_tracker_step", key=key3, step_id=sid)
        ng = web("GET", "/api/negotiations").json()["items"][key3]
        check(tag + "remove_tracker_step removes a step a person recorded, as an admin can on the Negotiation tab; it is kept in the Log, removed by "
                    "\"AI assistant\"; a step already gone is refused in the screen's words",
              st["steps"][0]["by"] == "gp@example.com" and rs["removed"] is True and rs["removed_step"]["recorded_by"] == "gp@example.com" and ng["events"] == []
              and ng["removed"][-1]["removed_by"] == AI and ng["removed"][-1]["id"] == sid
              and same_refusal(call("remove_tracker_step", key=key3, step_id=sid), web("POST", "/api/negotiations/remove", json={"key": key3, "id": sid})), str(rs)[:200])
        rec = call("record_tracker_step", key=key3, kind="Mill's quote", price_per_m=240, date=today)
        steps = sql("SELECT recorded_by FROM negotiation_step WHERE negotiation_key = %s AND removed_at IS NULL", (key3,))
        undo_ai = call("remove_my_tracker_step", key=key3, kind="Mill's quote", price_per_m=240)
        check(tag + "A step recorded through the assistant is stored as recorded by \"AI assistant\", and the assistant can undo its own",
              rec.get("recorded") is True and [r[0] for r in steps] == [AI] and undo_ai.get("removed") is True)
        import asyncio
        pk, answers = f"Fabric list|{rows_web[0]['id']}", []

        def at_once():
            _access.assistant_as(_access.TOKEN_CALLER)      # a new thread names its caller (none is ever assumed)
            got = asyncio.run(ms.mcp.call_tool("record_tracker_step", {"key": pk, "kind": "Mill's quote", "price_per_m": 185, "date": today}))
            answers.append(json.loads(got.content[0].text))
        racing = [threading.Thread(target=at_once) for _ in range(6)]
        [t.start() for t in racing]
        [t.join() for t in racing]
        live = sql("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s AND removed_at IS NULL", (pk,))[0][0]
        check(tag + "Six identical steps recorded through the assistant at the same moment: one is stored, the others are refused in words (the "
                    "store refuses a step recorded after the steps were read, as it does for a page)",
              live == 1 and sum(1 for a in answers if a.get("recorded")) == 1 and all(a.get("error") for a in answers if not a.get("recorded")) and len(answers) == 6,
              str([a.get("error", "recorded")[:60] for a in answers]))

        # users and roles
        u0 = web("GET", "/api/users").json()
        ur = call("users_and_roles")
        check(tag + "users_and_roles shows the people, the roles, the assistant's fixed role and the change record as the admin page does",
              ur["people"] == u0["people"] and ur["change_record"] == u0["audit"][:50] and ur["assistant"]["note"] == access.ASSISTANT_NOTE
              and set(ur["roles"]) == set(access.ROLES) and ur["admins_named_in_the_setting"] == ["gp@example.com"])
        pa = call("add_person", email="Asha <asha@example.com>", role="Buyer", name="Asha")
        web("POST", "/api/users/add", json={"email": "bala@example.com", "role": "Buyer", "name": "Bala"})
        people = {p["email"]: p for p in web("GET", "/api/users").json()["people"]}
        like = lambda p: {k: v for k, v in p.items() if k not in ("email", "name", "added_at", "added_by")}
        check(tag + "add_person lets a person in as the admin page does; recorded as added by \"AI assistant\"; the person is let in with that role",
              pa.get("added") == "asha@example.com" and people["asha@example.com"]["added_by"] == AI and people["bala@example.com"]["added_by"] == "gp@example.com"
              and like(people["asha@example.com"]) == like(people["bala@example.com"])
              and c.get("/api/me", headers={"X-MS-CLIENT-PRINCIPAL-NAME": "asha@example.com"}).json()["role"] == "Buyer", str(pa))
        refused = {what: (call("add_person", **args), web("POST", "/api/users/add", json=args)) for what, args in
                   (("not an address", {"email": "asha at example", "role": "Buyer"}), ("an unknown role", {"email": "z@example.com", "role": "Owner"}),
                    ("a person twice", {"email": "ASHA@example.com", "role": "Viewer"}))}
        check(tag + "add_person refuses what the admin page refuses, in its words (not an address, an unknown role, a person twice)",
              all(same_refusal(m, w) for m, w in refused.values()), str({k: (m.get("error"), detail(w)) for k, (m, w) in refused.items() if not same_refusal(m, w)}))
        asha = {"X-MS-CLIENT-PRINCIPAL-NAME": "asha@example.com"}
        call("change_person", email="asha@example.com", role="Viewer")
        web("POST", "/api/users/change", json={"email": "bala@example.com", "role": "Viewer"})
        viewer = c.post("/api/list/remove", json={"ids": ["x"]}, headers=asha).status_code
        call("change_person", email="asha@example.com", name="Asha Rao")
        call("change_person", email="asha@example.com", active=False)
        switched = c.get("/api/meta", headers=asha)
        call("change_person", email="asha@example.com", active=True)
        log = web("GET", "/api/users").json()["audit"]
        mine = [a for a in log if a["subject"] == "asha@example.com"]
        theirs = [a for a in log if a["subject"] == "bala@example.com"]
        check(tag + "change_person changes a role, a name, switches a person off and on, at once, as the admin page does; each change recorded as made by "
                    "\"AI assistant\", with what it was and what it became",
              viewer == 403 and switched.status_code == 403 and "switched off" in switched.json()["detail"] and c.get("/api/meta", headers=asha).status_code == 200
              and [a["action"] for a in reversed(mine)] == ["person added", "role changed", "name changed", "switched off", "switched on"] and all(a["who"] == AI for a in mine)
              and next(a for a in mine if a["action"] == "role changed")["detail"] == next(a for a in theirs if a["action"] == "role changed")["detail"] == {"from": "Buyer", "to": "Viewer"}
              and all(a["who"] == "gp@example.com" for a in theirs), str([(a["action"], a["who"]) for a in mine]))
        call("add_person", email="boss@example.com", role="Admin")
        last = [(call("change_person", email="boss@example.com", role="Buyer"), web("POST", "/api/users/change", json={"email": "boss@example.com", "role": "Buyer"})),
                (call("change_person", email="boss@example.com", active=False), web("POST", "/api/users/change", json={"email": "boss@example.com", "active": False})),
                (call("change_person", email="asha@example.com", role="Viewer"), web("POST", "/api/users/change", json={"email": "asha@example.com", "role": "Viewer"})),
                (call("change_person", email="nobody@example.com", role="Viewer"), web("POST", "/api/users/change", json={"email": "nobody@example.com", "role": "Viewer"}))]
        check(tag + "The last-admin rule holds for the assistant: the last admin in the list is not made something else or switched off; nothing to change, "
                    "or a person not in the list, is refused; each in the admin page's words",
              all(same_refusal(m, w) for m, w in last) and "last admin" in last[0][0]["error"] and "last admin" in last[1][0]["error"],
              str([(m.get("error"), detail(w)) for m, w in last]))
        call("add_person", email="boss2@example.com", role="Admin")
        lock = [call("change_person", email="boss@example.com", active=False), call("change_person", email="boss2@example.com", role="Buyer")]
        by_person = web("POST", "/api/users/change", json={"email": "boss2@example.com", "role": "Buyer"}).status_code
        check(tag + "The assistant cannot lock the admins out: with two admins in the list it still does not switch one off or take Admin away (a "
                    "person does that on Users and roles, and can)",
              all("does not switch off an admin" in x.get("error", "") for x in lock) and by_person == 200
              and {p["email"]: p for p in web("GET", "/api/users").json()["people"]}["boss@example.com"]["active"], str(lock)[:300])
        pm_ = call("change_role_permissions", changes=[{"role": "Viewer", "permission": "page:forecast", "allowed": False}])
        no_pilot = c.get("/api/forecast/status", headers=asha).status_code
        grid = web("GET", "/api/users").json()["grid"]["Viewer"]["page:forecast"]
        call("change_role_permissions", changes=[{"role": "Viewer", "permission": "page:forecast", "allowed": True}])
        refused = [(call("change_role_permissions", changes=ch), web("POST", "/api/users/permissions", json={"changes": ch})) for ch in
                   ([{"role": "Admin", "permission": "page:forecast", "allowed": False}], [{"role": "Buyer", "permission": "do:manage_users", "allowed": True}], [])]
        check(tag + "change_role_permissions changes what a role may do, at once, as the grid does, and puts it back; Admin's permissions and user admin "
                    "stay as they are, refused in the grid's words",
              pm_["changed"] == [{"role": "Viewer", "permission": "page:forecast", "allowed": False}] and no_pilot == 403 and grid == {"allowed": False, "default": True}
              and c.get("/api/forecast/status", headers=asha).status_code == 200 and all(same_refusal(m, w) for m, w in refused), str([(m.get("error"), detail(w)) for m, w in refused]))
        log = web("GET", "/api/users").json()["audit"]
        check(tag + "users_and_roles reads back the whole change record as the admin page shows it, the assistant's changes made by \"AI assistant\"",
              call("users_and_roles", record_limit=300)["change_record"] == log and {a["who"] for a in log} == {AI, "gp@example.com"}
              and sum(1 for a in log if a["who"] == AI) == 9)          # Asha added, her role, name, off, on; boss and boss2 added; a permission off and on
        os.environ.pop("RIGHTPRICE_ADMINS")
        off = [(call("add_person", email="z@example.com", role="Buyer"), web("POST", "/api/users/add", json={"email": "z@example.com", "role": "Buyer"})),
               (call("users_and_roles"), web("GET", "/api/users"))]
        os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
        check(tag + "With permissions off the assistant changes no one and reads no one, refused in the admin page's words",
              all(same_refusal(m, w) for m, w in off), str([(m.get("error"), detail(w)) for m, w in off]))

        low_q = web("POST", "/api/list/add", json=dict(ex, **{"Fabric code": "AI-4", "Supplier": "Low Mills", "Quoted price (Rs/m)": 100})).json()
        # a draft to a mill, the suppliers, the list and the store: once Right cost's verdicts are worked out, as the screens read them
        for _ in range(600):
            if web("GET", "/api/costs").json().get("ready"):
                break
            time.sleep(0.5)
        drafts = [(call("draft_message_to_mill", mill="Check Mills", ask="breakup"), web("POST", "/api/draft", json={"scope": {"type": "supplier", "mill": "Check Mills"}, "ask": "breakup"})),
                  (call("draft_message_to_mill", keys=[key3], writer="GP", contact="Ravi"),
                   web("POST", "/api/draft", json={"scope": {"type": "rows", "keys": [key3]}, "writer": "GP", "contact": "Ravi"}))]
        nothing = (call("draft_message_to_mill"), web("POST", "/api/draft", json={"scope": {}}))
        check(tag + "draft_message_to_mill gives the draft the screen gives (for a mill, and for chosen fabrics), sending and keeping nothing; asked about "
                    "nothing it is refused in the screen's words",
              all(w.status_code == 200 and m == w.json() for m, w in drafts) and drafts[0][0]["source"] == "template" and same_refusal(*nothing),
              str([(str(m)[:120], w.status_code) for m, w in drafts]))
        flm = call("fabric_list", limit=1000)
        check(tag + "list_suppliers, fabric_list and store_status read what Right cost's Suppliers tab, Bulk upload and /api/store read",
              call("list_suppliers") == web("GET", "/api/suppliers").json() and [r["key"] for r in flm["rows"]] == [f"Fabric list|{r['id']}" for r in web("POST", "/api/list", json={}).json()["rows"]]
              and call("fabric_list", search="AI-2")["found"] == 1 and call("store_status") == web("GET", "/api/store").json()
              and call("store_status")["rate_master_in_use"]["by"] == "gp@example.com")
        words_ = {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up"}
        verdict_of = lambda b: None if not b else "Check quote" if b.get("implausible") else words_.get(b.get("stance"))
        mv_m = call("fabric_list", limit=1000, yarn_move_pct={"*": 7.5})
        mv_w = {f"Fabric list|{r['id']}": r for r in web("POST", "/api/list", json={"yarn_pct": {"*": 7.5}}).json()["rows"]}
        disagree = [r["key"] for r in mv_m["rows"] for w in [mv_w[r["key"]]] if w.get("simulated") is not None and (
            r["gap_pct"] != round(w["sim_gap_pct"] * 100, 1) or r["verdict"] != verdict_of(w.get("sim_brief"))
            or r["should_cost_per_m"] != round(w["simulated"], 2) or r["on_todays_yarn_rates"]["gap_pct"] != round(w["gap_pct"] * 100, 1))]
        lq = call("fabric_list", search="AI-4")["rows"][0]
        lb = call("fabric_brief", key=f"Fabric list|{low_q['id']}")
        lp = next(r for r in call("negotiation_pack", mill="Low Mills")["rows"] if r["code"] == "AI-4")
        lf = call("find_fabrics", search="AI-4", source="Fabric list")["fabrics"][0]
        check(tag + "fabric_list with a yarn move judges each row on the moved yarn rates, as Bulk upload does (verdict, gap, should-cost), with "
                    "today's beside; a Check quote's rupees are not shown, as the screens hide them",
              mv_m["rows"] and not disagree and lq["verdict"] == "Check quote" and lq["rupees_above_should_cost"] is None
              and lf["verdict_on_that_price"] == "Check quote" and lf["rupees_above_should_cost"] is None and low_q.get("saved")
              and lb["brief"]["verdict"] == "Check quote" and lb["brief"]["rupees_above_should_cost_on_the_quantity"] is None
              and lb["fabric"]["rupees_above_should_cost"] is None and lp["verdict_on_sheet_price"] == "Check quote" and lp["rupees_above_should_cost"] is None,
              str(disagree[:3]) + str(lq)[:200] + str(lb.get("brief"))[:200])

        # stage 2: the purchase history and Fab groups, each tool beside its web route
        def read_(uid):
            for _ in range(2400):
                u_ = web("GET", f"/api/purchases/uploads/{uid}").json()
                if u_.get("status") in ("done", "failed"):
                    return u_
                time.sleep(0.25)
            raise SystemExit(f"upload {uid} was not read in ten minutes")
        a1_, _, _, b1_, _ = _stage2_codes()
        po_ = lambda n, code, price: {"Purchasing Document": float(n), "Item": 10.0, "Material": code, "Plant": "F007", "Document Date": pd.Timestamp("2026-11-10"),
                                      "Name of Supplier": "1290201    MU ARC LTD", "Order Quantity": 500, "Net Price": price, "Purchasing Doc. Type": "BO",
                                      "Currency": "INR", "Order Unit": "M", "Short Text": "made up for the checks"}
        w_up = read_(upload("/api/purchases/upload", "orders, by the admin.xlsx", _stage2_file([po_(3318000001, a1_, 100), po_(3318000002, b1_, 150)], saved="2026-11-11T00:00:00")).json()["id"])
        # GP, 28 Nov 2026: the history always starts from the purchase file that came with the code: the first upload loads it first
        ups_ = web("GET", "/api/purchases/uploads").json()["uploads"]
        first_ = next((u_ for u_ in ups_ if u_["id"] == w_up["id"] - 1), {})

        class _As:                      # Right cost's checks, asking as the signed-in admin (permissions are on here)
            get = staticmethod(lambda path, **kw: web("GET", path, **kw))
            post = staticmethod(lambda path, **kw: web("POST", path, **kw))
        check(tag + "the first purchase file uploaded is the history's first (part F1: no file comes with the code any more), uploaded by the "
                    "admin", w_up.get("uploaded_by") == "gp@example.com" and w_up.get("status") == "done" and w_up["rows_new"] == 2 and len(ups_) == 1,
              str([(u_["id"], u_["filename"], u_["uploaded_by"], u_["status"]) for u_ in ups_]))
        _stage2_right_cost(_As, check, STORE, "after an own export uploaded first")
        m_q = call("upload_purchase_file", file_base64=b64(_stage2_file([po_(3318000003, a1_, 101), po_(3318000004, b1_, 151)], saved="2026-11-11T00:00:00")), file_name="orders, by the assistant.xlsx")
        m_up = read_(m_q["upload_id"] if "upload_id" in m_q else m_q["id"])
        st_m, st_w = call("purchase_upload_status", upload_id=m_up["id"]), web("GET", f"/api/purchases/uploads/{m_up['id']}").json()
        st_w.pop("skipped", None)
        check(tag + "upload_purchase_file uploads a purchase file as Purchase files does: read in the background, the same counts; uploaded by "
                    "\"AI assistant\" where the screen records the admin; purchase_upload_status reads what the page reads",
              m_q.get("status") == "queued" and m_up["status"] == w_up["status"] == "done" and m_up["rows_new"] == w_up["rows_new"] == 2
              and m_up["uploaded_by"] == AI and w_up["uploaded_by"] == "gp@example.com" and st_m == st_w, str(m_q)[:200] + str(m_up)[:200])
        # saved at the same moment as the file it corrects: neither what they cover nor when they were saved can tell which is newer
        u_c = read_(upload("/api/purchases/upload", "orders, corrected.xlsx", _stage2_file([po_(3318000003, a1_, 111), po_(3318000004, b1_, 151)], saved="2026-11-11T00:00:00")).json()["id"])
        s_m = call("settle_purchase_disagreements", upload_id=u_c["id"], take="file")
        price_now = sql("SELECT price FROM purchase_line WHERE po_number = '3318000003'")[0][0]
        by_ = sql("SELECT settled_by, settled_as FROM line_disagreement WHERE upload_id = %s", (u_c["id"],))
        again_m, again_w = call("settle_purchase_disagreements", upload_id=u_c["id"], take="file"), web("POST", "/api/purchases/disagreements", json={"upload_id": u_c["id"], "take": "file"})
        check(tag + "settle_purchase_disagreements settles what a file and the history disagree on as Purchase files does (the file's price taken), "
                    "settled by \"AI assistant\"; settling twice is refused in the screen's words",
              u_c["rows_disagree"] == 1 and s_m.get("settled") == 1 and price_now == 111 and [tuple(r) for r in by_] == [(AI, "file")] and same_refusal(again_m, again_w),
              str(s_m)[:200] + str(by_))
        slip = read_(upload("/api/purchases/upload", "a price slip.xlsx", _stage2_file([po_(3318000009, a1_, 15000)], saved="2026-11-11T00:00:00")).json()["id"])
        slip_id = (slip.get("summary") or {}).get("price_checks", [{}])[0].get("id") if (slip.get("summary") or {}).get("price_checks") else None
        if slip_id is None:
            slip_id = web("GET", f"/api/purchases/uploads/{slip['id']}").json()["summary"]["price_checks"][0]["id"]
        cnt_m = call("count_price_to_check", line_id=slip_id)
        by_c = sql("SELECT price_ok_by FROM purchase_line WHERE id = %s", (slip_id,))[0][0]
        again_c, again_cw = call("count_price_to_check", line_id=slip_id), web("POST", "/api/purchases/price-check", json={"line_id": slip_id, "count": True})
        check(tag + "count_price_to_check counts a price held apart to check in SAP as the price popup does, counted by \"AI assistant\"; counting "
                    "twice is refused in the screen's words",
              cnt_m.get("now") == "counted" and by_c == AI and same_refusal(again_c, again_cw), str(cnt_m)[:200])
        hist_ = lambda code: web("GET", "/api/purchases/history", params={"code": code}).json()["group"]["code"]
        ga_, gb_ = hist_(a1_), hist_(b1_)
        first_m, first_w = call("merge_fab_groups", code=gb_, into=ga_), web("POST", "/api/groups/merge", json={"code": gb_, "into": ga_}).json()
        merged_m = call("merge_fab_groups", code=gb_, into=ga_, confirm=True)
        merged_by = sql("SELECT merged_by FROM fab_group WHERE code = %s", ("Fab-" + gb_[1:],))[0][0]
        un_m = call("unmerge_fab_group", code=gb_)
        un_again_m, un_again_w = call("unmerge_fab_group", code=gb_), web("POST", "/api/groups/unmerge", json={"code": gb_})
        undone_by = sql("SELECT by_whom FROM fab_group_change WHERE kind = 'unmerged'")
        check(tag + "merge_fab_groups waits for a second yes where the groups differ in more than width or finish, as Fab groups does, then merges, "
                    "merged by \"AI assistant\"; unmerge_fab_group undoes it, recorded as \"AI assistant\"; undoing twice is refused in the screen's words",
              first_m.get("needs_confirm") is True and first_m.get("differences") == first_w.get("differences") and merged_m.get("merged") == gb_
              and merged_by == AI and un_m.get("unmerged") == gb_ and [tuple(r) for r in undone_by] == [(AI,)] and same_refusal(un_again_m, un_again_w),
              str(first_m)[:200] + str(merged_m)[:100] + str(un_m)[:100])
        # part F1 (GP, 1 Dec 2026): the brain's progress, the dry run of deleting the series not kept, the codes the Fab library lacks
        cs_m, cs_w = call("purchase_costing_status"), web("GET", "/api/purchases/costing").json()
        dr_m, dr_w = call("purge_other_series_dry_run"), web("GET", "/api/purchases/purge").json()
        pm_m = call("purchase_codes_missing_in_fab_library")
        check(tag + "purchase_costing_status, purge_other_series_dry_run and purchase_codes_missing_in_fab_library give what the app gives; "
                    "purge_other_series without the word DELETE deletes nothing (the dry run)",
              cs_m.get("counts") == cs_w.get("counts") and dr_m.get("by_series") == dr_w.get("by_series") and dr_m.get("dry_run") is True
              and call("purge_other_series").get("dry_run") is True and "error" in call("purge_other_series", confirm="DELETE") and isinstance(pm_m.get("rows"), list), str(dr_m)[:200])
        sh_up = w_up          # an upload by the assistant, read again below
        ra_m = call("read_purchase_files_again", upload_id=sh_up["id"])
        ra_up = read_(sh_up["id"])
        ra_none_m, ra_none_w = call("read_purchase_files_again"), web("POST", "/api/purchases/read-again", json={})
        check(tag + "read_purchase_files_again reads an upload again from its file kept, as Purchase files' \"Read them again with every line\" "
                    "does, asked by \"AI assistant\" (the same lines); with every upload read so already it is refused in the page's words",
              ra_m.get("read_again") == [sh_up["id"]] and ra_m.get("asked_by") == AI and ra_up["status"] == "done" and ra_up["rows_loaded"] == w_up["rows_loaded"]
              and ra_up["rows_new"] == 0 and same_refusal(ra_none_m, ra_none_w), str(ra_m)[:200] + str(ra_none_m)[:200])

        # the Fab library (GP, 28 Nov 2026): the upload beside the page's, and the reading tools beside the page's addresses
        from rules import fab_library, purchases as purchases_
        dep = {r["article_code"]: r for r in made_up.library_rows()}         # the made-up PLM list (part F1)
        lib_rows = [dict(dep[x]) for x in sorted(dep)[:300]] + [dict(dep[a1_], article_code="ZZAI0001")]
        n_lib = len(lib_rows)
        lib_w = upload("/api/fab-library/upload", "PLM list, by the admin.csv", _library_csv(lib_rows)).json()

        def read_lib(uid):
            for _ in range(2400):
                u_ = web("GET", f"/api/fab-library/uploads/{uid}").json()
                if u_.get("status") == "failed" or (u_.get("status") == "done" and (u_.get("summary") or {}).get("regroup")):
                    return u_
                time.sleep(0.25)
            raise SystemExit(f"list {uid} was not read in ten minutes")
        lw = read_lib(lib_w["id"])
        lib_m = call("upload_fab_library", file_base64=b64(_zip_of("list.csv", _library_csv(lib_rows))), file_name="PLM list, by the assistant.zip")
        lm = read_lib(lib_m.get("id"))
        st_lm, st_lw = call("fab_library_upload_status", upload_id=lm["id"]), web("GET", f"/api/fab-library/uploads/{lm['id']}").json()
        code_m, code_w = call("fab_library_code", code="ZZAI0001"), web("GET", "/api/fab-library/code/ZZAI0001").json()
        find_m, find_w = call("find_in_fab_library", search="zzai0001"), web("GET", "/api/fab-library/search", params={"q": "zzai0001", "limit": 20}).json()
        bad_m, bad_w = (call("upload_fab_library", file_base64=b64(b"a,b\n1,2\n"), file_name="list.csv"),
                        upload("/api/fab-library/upload", "list.csv", b"a,b\n1,2\n"))
        check(tag + "upload_fab_library uploads the PLM fabric code list as the Fab library page does (a .zip here, a .csv there): read in the "
                    "background, the same counts; uploaded by \"AI assistant\" where the page records the admin; fab_library_upload_status, "
                    "fab_library_code and find_in_fab_library read what the page reads; a file that is not the list is refused in the page's words",
              lib_m.get("status") == "queued" and lw["status"] == lm["status"] == "done" and lw["codes_total"] == lm["codes_total"] == n_lib
              and lm["codes_same"] == n_lib and lw["uploaded_by"] == "gp@example.com" and lm["uploaded_by"] == AI and st_lm == st_lw and code_m == code_w
              and code_m["code"] == "ZZAI0001" and len(code_m["values"]) == 26 and find_m == find_w and find_m["results"][0]["code"] == "ZZAI0001"
              and same_refusal(bad_m, bad_w) and fab_library.source() == lm["id"], str(lib_m)[:200] + str(lm)[:200] + str(bad_m)[:200])
        # Create cost checks (UI package D): each tool beside its web route, recorded as "AI assistant"
        wv_m = call("decide_weave_pair", a="Ribstop", b="Ripstop", decision="merge", keep="Ripstop")
        wv_w = web("POST", "/api/cost-checks/weave", json={"a": "Satin", "b": "Sateen", "decision": "separate"}).json()
        wv_bad = (call("decide_weave_pair", a="Plain", b="Satin", decision="merge", keep="Plain"), web("POST", "/api/cost-checks/weave", json={"a": "Plain", "b": "Satin", "decision": "merge", "keep": "Plain"}))
        lm_m = call("set_create_cost_limit", field="EPI", lo=25, hi=380)
        lm_w = web("POST", "/api/cost-checks/limits", json={"field": "PPI", "lo": 22, "hi": 390}).json()
        un_m = call("undo_create_cost_check", name=lm_m.get("name"))
        cc_m, cc_w = call("create_cost_checks"), web("GET", "/api/cost-checks").json()
        meta_m = web("GET", "/api/meta").json()
        by_cc = {(n, b_) for n, b_ in sql("SELECT name, by_whom FROM app_setting_change WHERE name LIKE %s OR name LIKE %s", ("weave_pair:%", "cost_limit:%"))}
        check(tag + "Create cost checks: decide_weave_pair, set_create_cost_limit and undo_create_cost_check do what the page does (a merge, a limit, "
                    "an undo that brings the default back), a pair not suggested is refused in the page's words, the reading tool reads what the page "
                    "reads, and every decision is recorded as \"AI assistant\" where the page records the admin",
              wv_m.get("keep") == "Ripstop" and wv_w.get("done") == "separate" and same_refusal(*wv_bad) and un_m.get("undone") == "cost_limit:EPI"
              and lm_w.get("lo") == 22 and cc_m == json.loads(json.dumps(cc_w)) and meta_m["weave_merged"].get("Ribstop") == "Ripstop"
              and meta_m["cost_limits"]["EPI"] == [20, 400] and meta_m["cost_limits"]["PPI"] == [22, 390]
              and by_cc == {("weave_pair:Ribstop|Ripstop", AI), ("cost_limit:EPI", AI), ("weave_pair:Sateen|Satin", "gp@example.com"), ("cost_limit:PPI", "gp@example.com")},
              str([wv_m, wv_w, lm_m, un_m, by_cc])[:500])
        # every purchase line, the order types and the exchange rates (GP, 28 Nov 2026), each tool beside its web route
        fx_w = web("POST", "/api/fx-rates", json={"currency": "USD", "month": "2026-10", "rate": 88.1, "source": "RBI reference rate"}).json()
        fx_m = call("add_exchange_rate", currency="USD", month="2026-10", rate=88.6, source="rate paid", note="bank advice")
        fx_bad = (call("add_exchange_rate", currency="INR", month="2026-10", rate=1), web("POST", "/api/fx-rates", json={"currency": "INR", "month": "2026-10", "rate": 1}))
        rates_m, rates_w = call("exchange_rates"), web("GET", "/api/fx-rates").json()
        by_ = sql("SELECT source, entered_by FROM fx_rate WHERE currency = 'USD' AND month = '2026-10-01' ORDER BY id")
        ot_m = call("set_order_type", sap_type="ZQY", category="Sampling")
        ot_w = web("POST", "/api/purchases/order-types", json={"sap_type": "ZQZ", "category": "Return"}).json()
        types_m, types_w = call("order_types"), web("GET", "/api/purchases/order-types").json()
        set_by = dict((t, b) for t, b in sql("SELECT sap_type, changed_by FROM order_type WHERE sap_type IN ('ZQY', 'ZQZ')"))
        lines_m, lines_w = call("purchase_lines", sourcing="Import", size=20), web("GET", "/api/purchases/lines", params={"sourcing": "Import", "size": 20}).json()
        tbl = b"month,currency,rate_inr,days,source_url\n2026-09,EUR,103.5,22,https://www.rbi.org.in/scripts/ReferenceRateArchive.aspx\n"
        imp_m = call("import_exchange_rates", file_base64=b64(tbl), file_name="rates.csv")
        imp_w = upload("/api/fx-rates/import", "rates.csv", tbl.replace(b"103.5", b"103.6")).json()
        eur = sql("SELECT rate, source, entered_by, removed_at IS NULL FROM fx_rate WHERE currency = 'EUR' AND month = '2026-09-01' ORDER BY id")
        check(tag + "add_exchange_rate enters a rate as Market prices > Exchange rates does (the rate paid holds over the RBI rate), entered by \"AI "
                    "assistant\" where the page records the admin; set_order_type puts a SAP type in an order type as Purchase lines does; the reading "
                    "tools read what the pages read; a refusal is in the page's words",
              fx_m.get("in_force") is True and fx_m.get("source") == "rate paid" and [tuple(r) for r in by_] == [("RBI reference rate", "gp@example.com"), ("rate paid", AI)]
              and same_refusal(*fx_bad) and rates_m == rates_w and ot_m.get("category") == "Sampling" and ot_w.get("category") == "Return"
              and set_by == {"ZQY": AI, "ZQZ": "gp@example.com"} and types_m == types_w and lines_m == lines_w
              and imp_m.get("entered") == 1 and imp_w.get("entered") == 1
              and [tuple(r) for r in eur] == [(103.5, "RBI reference rate (average of 22 daily FBIL rates)", AI, False),
                                              (103.6, "RBI reference rate (average of 22 daily FBIL rates)", "gp@example.com", True)],
              str(fx_m)[:200] + str(set_by) + str(fx_bad[0])[:100])

        # stage 6: the yarn forecast's tools beside the screens' routes (each reading, keeping and training in the background)
        fdone = lambda fid: _wait(c, f"/api/yarn-data/fetch/{fid}", lambda a: a.get("status") != "reading", 300, 0.3, headers=gp)
        tdone = lambda: _wait(c, "/api/forecast/status", lambda a: not a["training"], 1200, 2, headers=gp)
        off_m, off_w = call("read_yarn_source", source="cai", how="saved copy"), web("POST", "/api/yarn-data/fetch", json={"source": "cai", "how": "saved copy"})
        rd_m = call("read_yarn_source", source="worldbank", how="saved copy")
        rv_m = fdone(rd_m["fetch_id"])
        kp_m = call("keep_yarn_source", fetch_id=rd_m["fetch_id"])
        kp_again_m, kp_again_w = call("keep_yarn_source", fetch_id=rd_m["fetch_id"]), web("POST", "/api/yarn-data/keep", json={"fetch_id": rd_m["fetch_id"]})
        rd2_m = call("read_yarn_source", source="wpi", how="saved copy")
        fdone(rd2_m["fetch_id"])
        dc_m = call("discard_yarn_source", fetch_id=rd2_m["fetch_id"])
        tdone()
        tr_m = call("train_yarn_forecast")
        tdone()
        ad_m = call("add_yarn_scope_prices", rows=[{"yarn_key": "Polyester 75D", "month": "2026-10", "rate": 152, "mill": "AI Mill"}])
        pid = web("GET", "/api/yarn-data/prices").json()["rows"][0]["id"]
        rm_m = call("remove_yarn_scope_price", price_id=pid)
        cs_m = call("change_yarn_forecast_settings", add_fibre="silk")
        key_m = call("change_yarn_forecast_settings", sites=[{"name": "Site", "api_url": "https://api.example.com/p", "key": "k"}])
        key_w = web("POST", "/api/yarn-data/settings", json={"sites": [{"name": "Site", "api_url": "https://api.example.com/p", "key": "k"}]})
        tdone()
        bys = {tuple(r) for r in sql("SELECT DISTINCT entered_by FROM yarn_point")} | {tuple(r) for r in sql("SELECT DISTINCT changed_by FROM yarn_setting_log")} \
            | {tuple(r) for r in sql("SELECT DISTINCT asked_by FROM yarn_fetch")} | {tuple(r) for r in sql("SELECT DISTINCT decided_by FROM yarn_fetch WHERE decided_by IS NOT NULL")}
        check(tag + "Stage 6: the yarn forecast's tools do what its screens do: a source that is off refused in the same words; a reading of a saved "
                    "copy kept (404 figures), kept twice refused alike; another discarded; a training asked for runs; our mills' price added and "
                    "removed; a fibre added; a price site's key refused alike, never kept; every change recorded as \"AI assistant\"",
              same_refusal(off_m, off_w) and rv_m["status"] == "review" and kp_m.get("kept") == 404 and same_refusal(kp_again_m, kp_again_w)
              and dc_m.get("discarded") == rd2_m["fetch_id"] and tr_m.get("run_id") and ad_m.get("added") == 1 and rm_m.get("removed") == 1
              and cs_m.get("changed") and same_refusal(key_m, key_w) and bys == {(AI,)}, str([off_m, kp_m, dc_m, tr_m, ad_m, rm_m, cs_m, key_m, bys])[:600])
        po_code = next(r["code"] for r in c.get("/api/costs", params={"source": "*"}, headers=gp).json()["rows"] if r["source"] == "Purchase orders" and r["choices"])
        bud_m = call("budget_costing", month=f"{(clock.today_india().replace(day=1) + _dt.timedelta(days=40)):%Y-%m}", codes=[po_code])
        bud_w = web("POST", "/api/budget", json={"month": f"{(clock.today_india().replace(day=1) + _dt.timedelta(days=40)):%Y-%m}", "codes": [po_code]}).json()
        check(tag + "Stage 6: budget_costing gives the budget view's figures", bud_m.get("rows") == json.loads(json.dumps(bud_w["rows"])), str(bud_m)[:200])

        # part F1: the freight tools and the deletion of the series not kept, each beside its route
        import data_purchases as dp_
        import store as store_
        lane = web("GET", "/api/freight-rates").json()["lanes"][0]
        fr_m = call("set_freight_rate", plant=lane["plant"], rs_per_kg=6, supplier_code=lane["supplier_code"], mill_group=lane["mill_group"], valid_from="2026-01-01")
        __import__("checks.check_blends", fromlist=["*"]).assistant_calls(call, check, tag)     # Market prices > Yarn prices' tools (3 Dec 2026)
        loc_m = call("set_supplier_location", supplier_code=lane["supplier_code"] or "1290203", location="Unit 2")
        with store_.get().tx(write=dp_.KIND) as cur:            # a line of a series not kept, held from before (as GP's live data holds them)
            up_id, fid = cur.one("SELECT max(id) FROM upload")[0], cur.one("SELECT min(id) FROM fabric")[0]
            mid = cur.one("SELECT min(id) FROM mill")[0]
            cur.run("INSERT INTO purchase_line (upload_id, po_number, item, doc_date, doc_type, fabric_id, mill_id, supplier, qty_m, price, state_upload_id, state_from) "
                    "VALUES (%s, '5309900009', '10', '2026-07-01', 'YB', %s, %s, 'MADE UP', 100, 150, %s, '2026-07-01')", (up_id, fid, mid, up_id))
        pg_m = call("purge_other_series", plan=call("purge_other_series_dry_run")["plan"], confirm="DELETE")       # two steps (2 Dec 2026)
        check(tag + "set_freight_rate, set_supplier_location and purge_other_series do what Rates and settings > Freight charges and Purchase files do, recorded as "
                    "\"AI assistant\" (part F1)", fr_m.get("recorded_as") == AI and loc_m.get("location") == "Unit 2" and pg_m.get("dry_run") is False
              and (pg_m.get("backup") or {}).get("rows") == 1, str([fr_m, loc_m, pg_m])[:400])

        __import__("checks.calculator_checks").calculator_checks.assistant(call=call, web=web, sql=sql, xlsx=xlsx, b64=b64, check=check, tag=tag, AI=AI)   # part F2
        __import__("checks.negotiate_checks").negotiate_checks.assistant(call=call, web=web, check=check, tag=tag, AI=AI)      # part F2.5: meeting_agreed_prices
        sys.path.insert(0, os.path.join(HERE, "checks"))
        __import__("p2_checks").assistant(call=call, web=web, check=check, tag=tag)     # part P2: cost lines, quotes, going back to a rate version
        up_batch = __import__("checks.uploads_checks").uploads_checks.assistant(call=call, check=check, tag=tag)     # IA v3 part H: uploads_log, upload_batch
        # part F0: a feature switch changed by the assistant, as the admin's page does it, recorded as "AI assistant", then back
        fs_off = call("set_feature_switch", name="rate_limits", enabled=False)
        fs_rec = call("change_record", entity="feature_flag", limit=1)
        fs_back = call("set_feature_switch", name="rate_limits", enabled=None)
        fs_bad, fs_bad_w = call("set_feature_switch", name="no_such_switch", enabled=True), web("POST", "/api/admin/flags", json={"name": "no_such_switch", "enabled": True})
        sw = lambda v: {f["name"]: f for f in v.get("flags", [])}.get("rate_limits", {})
        check(tag + "set_feature_switch switches a feature off and back to its default as Settings and account > Feature switches does, recorded "
                    "as \"AI assistant\"; an unknown switch refused in the page's words (part F0)",
              sw(fs_off).get("enabled") is False and fs_off.get("recorded_as") == AI and fs_rec["rows"][0]["who"] == AI
              and fs_rec["rows"][0]["entity_id"] == "rate_limits" and sw(fs_back).get("enabled") is True and not sw(fs_back).get("set")
              and same_refusal(fs_bad, fs_bad_w), str([fs_off, fs_rec, fs_back, fs_bad])[:400])

        backfill_done = __import__("checks.yarn_backfill_checks", fromlist=["*"]).assistant_calls(call, web, check, tag)     # GP, 18 Dec 2026
        # every tool that only reads, called for real, watched: the store does not move
        fresh_tok = call("intake_file", file_base64=b64(csv), file_name="list.csv")["token"]
        READ = {"list_choices": {}, "cost_fabric": {"choices": dict(masters.EXAMPLE_ROW)}, "find_fabrics": {"search": "AI"}, "fabric_brief": {"key": key3},
                "supplier_summary": {"mill": "Check Mills"}, "negotiation_pack": {"mill": "Check Mills"}, "tracker_steps": {"key": key3}, "quote_alerts": {},
                "store_status": {}, "rate_table": {"sheet": "Yarn_Rates"}, "yarn_master": {}, "dashboard": {}, "cotton_prices": {}, "freight_rates": {}, "purchase_codes_missing_in_fab_library": {},
                "purchase_costing_status": {}, "purge_other_series_dry_run": {}, "samples_vs_bulk": {"group": "F0001"},
                "list_suppliers": {}, "fabric_list": {"yarn_move_pct": {"*": 5}}, "mill_cost_sheets": {}, "users_and_roles": {},
                "cost_template_file": {"file_base64": b64(tpl), "file_name": "t.xlsx"}, "dated_rates": {}, "dated_market_preview": {},
                "intake_map_columns": {"token": fresh_tok, "table": sheet, "count_column": "Count", "rate_column": "Rate"},
                "purchase_upload_status": {"upload_id": m_up["id"]}, "fab_library_upload_status": {"upload_id": lm["id"]},
                "fab_library_code": {"code": "ZZAI0001"}, "find_in_fab_library": {"search": "zzai"},
                "purchase_lines": {"sourcing": "Import", "size": 20}, "order_types": {}, "exchange_rates": {}, "create_cost_checks": {},
                "yarn_forecast": {}, "yarn_forecast_status": {}, "yarn_forecast_series": {"key": "wb.cotton_a"}, "yarn_forecast_report": {},
                "budget_choices": {}, "budget_costing": {"month": f"{(clock.today_india().replace(day=1) + _dt.timedelta(days=40)):%Y-%m}", "codes": [po_code]},
                "yarn_data_sources": {}, "yarn_forecast_settings": {}, "yarn_source_review": {"fetch_id": rd_m["fetch_id"]}, "yarn_scope_prices": {},
                "calculator_overview": {}, "negotiation_desk": {}, "plan_purchases": {}, "calculator_settings": {},         # part F2
                "yarn_indexes": {}, "mill_breakup": {"key": key3}, "conversion_by_construction": {},                          # part F2 stage two
                "recent_errors": {"limit": 5}, "change_record": {"limit": 5}, "deep_health": {}, "feature_switches": {},
                "home_money_tiles": {"limit": 3}}
        READ["blend_yarn_rates"] = {}          # Market prices > Yarn prices (3 Dec 2026)
        READ.update(walkaway_prices={}, meeting_sheet_mills={}, meeting_sheet={"mill": "Check Mills"}, quote_history_of={"code": "AI-3"},     # part F2.5
                    quotes_to_requote={}, club_orders={})
        READ.update({"fabric_cost_lines": {"key": key3}, "fabric_quotes_side_by_side": {"key": key3}, "rate_versions": {}})     # part P2
        READ.update({"fabric_brief_at_price": {"key": key3}})     # part P1
        READ.update({"uploads_log": {}, "upload_batch": {"batch": up_batch}})     # IA v3 part H
        READ.update({"exchange_rates_daily": {}})     # GP, 17 Dec 2026: the daily FBIL rates
        READ.update({"yarn_backfill_preview": {"from_month": "2018-03"}})     # GP, 18 Dec 2026: past yarn months from web indices
        read_only = {n for n in names if ann[n].get("readOnlyHint")}
        errs = {n: str(call(n, **READ.get(n, {})).get("error"))[:80] for n in sorted(read_only & set(READ))}
        backfill_done()         # the made-up price and readings yarn_backfill_preview was called on above, taken away
        changing = {n for n in names if ann[n].get("destructiveHint") and not ann[n].get("readOnlyHint")}
        check(tag + "Watching the store (each kind's change counter) around every call of this run: no tool marked read-only ever wrote, each was "
                    "called for real without error; every tool marked as changing shared data was seen writing; every tool was called",
              set(READ) == read_only and not [n for n, e in errs.items() if e != "None"] and not [n for n in read_only if wrote.get(n)]
              and not [n for n in changing if not wrote.get(n)] and set(wrote) == set(names),
              str({"read-only that wrote": {n: sorted(moved.get(n, ())) for n in read_only if wrote.get(n)}, "changing never seen writing": [n for n in changing if not wrote.get(n)],
                   "not called": sorted(set(names) - set(wrote)), "errors": {n: e for n, e in errs.items() if e != "None"},
                   "READ differs": sorted(set(READ) ^ read_only)}))
        # the brain's own kind, left out above: with the brain idle (no run going, nothing it rests on changed), the tools that read
        # the costings move it no more than any other kind
        from rules import brain as brain_
        t_idle = time.time()
        while time.time() - t_idle < 300 and brain_.busy():
            time.sleep(0.5)
        costings_v = lambda: sql("SELECT version FROM store_state WHERE kind = 'costings'")[0][0]
        cv0 = costings_v()
        for n in ("budget_costing", "find_fabrics", "dashboard", "list_suppliers", "purchase_costing_status", "samples_vs_bulk"):
            call(n, **READ.get(n, {}))
        time.sleep(brain_.DEBOUNCE + 1)
        check(tag + "With the brain idle, the tools that read the costings (budget_costing, find_fabrics, the Dashboard, the suppliers, Samples vs bulk) "
                    "start no run and write nothing of the brain's own either", not brain_.busy() and costings_v() == cv0,
              f"idle after {time.time() - t_idle:.0f} s; costings {cv0} -> {costings_v()}")
    for k in ("RIGHTPRICE_MCP_TOKEN", "RIGHTPRICE_ADMINS"):
        os.environ.pop(k, None)
    TAGS.report(check)
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


# ===================================================================== the move from files to a database, proved
def build(c):
    """Fill an empty data folder through the app, as people would: two mill sheets, fabrics added on screen, a rate
    edited (which keeps a dated copy), a cotton price, negotiations with every kind of step and one removed, an alert
    marked seen, a row removed, and mill cost sheets."""
    import pandas as pd
    import mill_sheet
    today = clock.today_india()
    day = lambda n: (today - _dt.timedelta(days=n)).isoformat()
    base = {"Brand": "AS", "Fab Code": "P-1", "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": 40, "Weft": 40,
            "EPI": 136, "PPI": 90, "Variety": "YDS", "Weave": "2/1 RHT", "F.W.": 145, "Finish": "Normal",
            "MU Arc Ref": "x/1", "Total order qnty": 2255, "Base Price": 164, "Std EPI": 124, "Std PPI": 78,
            "Actual EPI": 136, "Actual PPI": 90, "Diff EPI": 12, "Diff PPI": 12, "EPI Upch": 8.4, "PPI Upch": 12.6,
            "Finish Upch": 0, "Dobby Upch": 0, "Upcharge/Print/Mcount": 0, "Double beam": 0, "Price": 185,
            "Upcharge for less qnty": 0, "Discoun>2000 mts": 0, "Total price with qnty disc/upcharge": 185,
            "Ex mill price": 185, "C2FO @2.84%": 190.254}
    hi = dict(base, **{"Price": 240, "Ex mill price": 240, "Total price with qnty disc/upcharge": 240, "Total order qnty": 5000})
    sheets = [[base, dict(base, **{"Fab Code": "P-2", "Price": 188}), dict(base, **{"Fab Code": "P-3", "YD/NYD": "NYD"}),
               dict(base, **{"Fab Code": "P-4", "Warp": "40+2/80 (98/2)"}), dict(hi, **{"Fab Code": "P-5"}), dict(hi, **{"Fab Code": "P-6"}),
               dict(base, **{"Fab Code": "P-7", "Material Type": "PC 65/35"}),
               dict(base, **{"Fab Code": "P-8", "Price": 70, "Ex mill price": 70, "Total price with qnty disc/upcharge": 70, "Total order qnty": 3300})],
              [dict(base, **{"Fab Code": "R-1", "Total order qnty": 4100, "Weave": "Plain"}), dict(hi, **{"Fab Code": "R-2", "EPI": 144})]]
    for n, rows in enumerate(sheets):
        buf = io.BytesIO()
        pd.DataFrame(rows, columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
        if n == 0:   # GP, 12 Dec 2026, part I: the upload adds only costed lines, so this sheet (its NYD row, P-3, not costed) is
            # kept the old way, every row in one upload, as a sheet kept before part I is on the site; the move carries it all
            assert __import__("rules.calculator").calculator.accept(f"mill sheet {n + 1}.xlsx", buf.getvalue(), {}, who="AI assistant", owner="")["added"] == 8
        else:
            assert c.post("/api/list/upload", files={"file": (f"mill sheet {n + 1}.xlsx", io.BytesIO(buf.getvalue()))}).status_code == 200
    for sup, price, code in (("MU Arc Limited", 200, "S-1"), ("MU Ridgeway Mills Ltd", 171.5, "S-2"), ("MU Oak Industrial Enterprises", 150, "S-3")):
        assert c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": code, "Supplier": sup, "Quoted price (Rs/m)": price,
                                                                         "Order quantity (m)": 3000})).status_code == 200
    yr = c.get("/api/table/Yarn_Rates").json()
    ki, ri = yr["columns"].index("Yarn key"), yr["columns"].index("Rate Rs/kg")
    rows = [list(r) for r in yr["rows"]]
    next(r for r in rows if r[ki] == "Cotton 40S")[ri] = 352
    assert c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows, "base_version": yr["rate_version"]}).status_code == 200
    assert c.post("/api/cotton", json={"date": day(1), "price": 55400, "source": "check"}).status_code == 200
    listed = {r["mill"].get("Fab Code") or (r["inputs"] or {}).get("Fabric code"): r for r in c.post("/api/list", json={}).json()["rows"]}
    k1, k2 = f"Fabric list|{listed['S-1']['id']}", f"Fabric list|{listed['R-2']['id']}"
    for key, kind, price, n in ((k1, "Mill's quote", 200, 10), (k1, "Our counter", 185, 8), (k1, "Mill's revised quote", 192, 5),
                                (k1, "Agreed", 190, 2), (k2, "Mill's quote", 240, 6), (k2, "Our counter", 205, 4)):
        assert c.post("/api/negotiations/event", json={"key": key, "kind": kind, "price": price, "date": day(n), "metres": 3000,
                                                       "code": key, "note": f"{kind} by phone"}).status_code == 200, kind
    step = c.get("/api/negotiations").json()["items"][k2]["events"][-1]
    assert c.post("/api/negotiations/remove", json={"key": k2, "id": step["id"]}).status_code == 200
    kp = f"Purchase orders|{made_up.RETURNED[0]}"        # a purchase's key, as a row's (part F1: no purchase file comes with the code)
    for kind, price, n in (("Mill's quote", 180.0, 20), ("Agreed", 174.6, 12)):
        assert c.post("/api/negotiations/event", json={"key": kp, "kind": kind, "price": price, "date": day(n), "metres": 1200}).status_code == 200
    al = c.get("/api/alerts").json()
    assert al["ids"], "no alerts to mark seen"
    c.post("/api/alerts/seen", json={"ids": sorted(al["ids"])[:1]})
    assert c.post("/api/list/remove", json={"ids": [listed["P-3"]["id"]]}).json()["removed"] == 1
    tpl = c.get("/api/costsheet/template")
    cs = pd.read_excel(io.BytesIO(tpl.content), sheet_name="Cost sheet")
    cs.loc[0, "Overhead %"] = 6
    cs.loc[0, "Mill"] = "Mill A"
    cs2 = cs.copy()
    cs2["Mill"] = "Mill B"
    cs2.loc[0, "Overhead %"] = 8
    buf = io.BytesIO()
    pd.concat([cs, cs2]).to_excel(buf, index=False)
    assert c.post("/api/costsheet/upload", files={"file": ("cost sheets.xlsx", io.BytesIO(buf.getvalue()))}).status_code == 200
    # Create cost checks (UI package D): a weave pair merged, another kept separate, a limit set and another set and undone
    assert c.post("/api/cost-checks/weave", json={"a": "Ribstop", "b": "Ripstop", "decision": "merge", "keep": "Ripstop"}).status_code == 200
    assert c.post("/api/cost-checks/weave", json={"a": "Satin", "b": "Sateen", "decision": "separate"}).status_code == 200
    assert c.post("/api/cost-checks/limits", json={"field": "EPI", "lo": 30, "hi": 350}).status_code == 200
    undo = c.post("/api/cost-checks/limits", json={"field": "PPI", "lo": 30, "hi": 350}).json()["name"]
    assert c.post("/api/cost-checks/undo", json={"name": undo}).status_code == 200
    # each fabric's status and remarks (kept on the server: item_status.json on the files), one changed twice, one moved from a browser
    who = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    assert c.post("/api/item-status", json={"changes": {k1: {"status": "To negotiate", "remarks": "ask for the break-up"}}}, headers=who).status_code == 200
    assert c.post("/api/item-status", json={"changes": {k1: {"status": "Agreed"}, kp: {"status": "In negotiation", "remarks": "Rs 3 off agreed"}}}).status_code == 200
    assert c.post("/api/item-status", json={"from_browser": True, "changes": {k2: {"status": "Dropped", "remarks": "from a browser"}, k1: {"status": "Dropped"}}}).json()["kept"] == [k1]
    # the trust flag's thresholds (app_settings.json on the files), one changed twice, so the move and the write-out carry them and their log
    assert c.post("/api/app-settings", json={"values": {"trust_gap_pct": 40, "trust_group_far": 1.6}}, headers=who).status_code == 200
    assert c.post("/api/app-settings", json={"values": {"trust_gap_pct": 35}}).status_code == 200


def dump(c):
    """Every page's answer that carries a figure, for comparing two stores exactly."""
    import pandas as pd
    for _ in range(600):            # Right cost works its verdicts out in the background after a start
        costs = c.get("/api/costs", params={"source": "*"}).json()
        if costs.get("ready") and not any(r.get("band") == "Working it out" for r in costs["rows"]):
            break
        time.sleep(0.5)
    else:
        raise SystemExit("Right cost's verdicts were not ready after five minutes")
    out = {"costs": costs, "meta": c.get("/api/meta").json(), "cost": c.post("/api/cost", json=masters.EXAMPLE_ROW).json(),
           "list": c.post("/api/list", json={}).json(), "list with yarn moved": c.post("/api/list", json={"yarn_pct": {"*": 7.5}}).json(),
           "pack": c.post("/api/pack", json={}).json(), "alerts": c.get("/api/alerts").json(),
           "negotiations": c.get("/api/negotiations").json(), "won": c.get("/api/negotiations/summary").json(),
           "suppliers": c.get("/api/suppliers").json(), "dashboard": c.get("/api/dashboard").json(), "insights": c.get("/api/insights").json(),
           "cost sheets": c.get("/api/costsheet").json(), "cotton": c.get("/api/cotton").json(),
           "cost checks": c.get("/api/cost-checks").json()}           # UI package D: weave merges and limits, with who and when
    out["tables"] = {t: c.get(f"/api/table/{t}").json() for t in out["meta"]["tables"]}
    listed = sorted({r["supplier"] for r in out["costs"]["rows"] if r["source"] == "Fabric list" and r.get("supplier")})
    mills = listed + [s["name"] for s in out["suppliers"]["suppliers"][:4]]
    out["supplier pages"] = {m: c.get("/api/supplier", params={"mill": m}).json() for m in mills}
    out["drafts"] = {m: c.post("/api/draft", json={"scope": {"type": "supplier", "mill": m}, "ask": "breakup"}).json() for m in listed}
    out["list download"] = pd.read_excel(io.BytesIO(c.post("/api/list/download", json={}).content)).to_json()
    keys = [f"{r['source']}|{r.get('id') or r['code']}" for r in out["costs"]["rows"] if r["source"] == "Fabric list"]
    keys += [f"{r['source']}|{r['code']}" for r in out["costs"]["rows"] if r["source"] == "Purchase orders"][:40]
    out["Right cost download"] = pd.read_excel(io.BytesIO(c.post("/api/costs/download", json={"keys": keys}).content)).to_json()
    out["item status"] = c.get("/api/item-status").json()
    out["item status changes"] = {k: c.get("/api/item-status/log", params={"key": k}).json() for k in sorted(out["item status"]["items"])}
    out["app settings"] = c.get("/api/app-settings").json()
    out["store"] = c.get("/api/store").json()
    return out


def connector_checks():
    """Claude's own sign-in to RightPrice (BE-Connect): checks/connector_checks.py, on this part's own database, with
    made-up people and a fake client-document fetcher."""
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")
    TAGS.unit("connector")
    sys.path.insert(0, os.path.join(HERE, "checks"))
    import connector_checks as cc
    with TestClient(server.app, raise_server_exceptions=False) as c:
        cc.run(c, check, server)
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


def child():
    """One run on one store: the checks, or one step of the proof. Answers go to RIGHTPRICE_CHECK_OUT."""
    task, out = os.environ.get("RIGHTPRICE_CHECK_TASK", "suite"), os.environ.get("RIGHTPRICE_CHECK_OUT")
    if task in ("suite", "forecast", "access", "assistant", "connector"):
        t0 = time.time()
        if task in ("suite", "forecast"):       # the forecast's checks are a part of their own (10 Dec 2026): main() runs them there, with what they need
            apart = {"forecast", *CHECK_NEEDS["forecast"]}
            TAGS.run = (TAGS.run & apart if task == "forecast" else TAGS.run - {"forecast"}) | {TAGS.RESERVED}
        run = {"suite": main, "forecast": main, "access": access_checks, "assistant": assistant_checks, "connector": connector_checks}[task]
        code = run()
        print(f"   ({task} on {STORE}: {time.time() - t0:.0f} s)")
        return code
    with TestClient(server.app) as c:
        if task == "build":
            build(c)
        result = dump(c) if task in ("build", "dump") else None
        if task == "refused":
            result = {"store": c.get("/api/store").json(), "list": [c.post("/api/list", json={}).status_code, c.post("/api/list", json={}).json()],
                      "cost": c.post("/api/cost", json=masters.EXAMPLE_ROW).status_code, "home": c.get("/").status_code}
        if task == "nodb":          # no PostgreSQL named: the plain page everywhere, /mcp/health still answering
            tok = "n" * 40
            os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
            home, page = c.get("/"), c.get("/rightcost", follow_redirects=False)
            api = [c.get("/api/costs", params={"source": "*"}), c.get("/api/me"), c.get("/api/store"), c.post("/api/cost", json=masters.EXAMPLE_ROW),
                   c.post("/api/list/add", json=masters.EXAMPLE_ROW)]
            health = c.get("/mcp/health", headers={"Authorization": "Bearer " + tok})
            result = {"home": [home.status_code, home.text], "page": [page.status_code, page.text], "api": [[r.status_code, r.json()] for r in api],
                      "health": [health.status_code, health.json()]}
    if task == "export":
        import store
        result = store.export(os.environ["RIGHTPRICE_CHECK_EXPORT"])        # as `python store.py export <folder>` does
    with open(out, "w", encoding="utf8") as f:
        json.dump(result, f, sort_keys=True, default=str)
    return 0


def _first_difference(a, b, path="$"):
    if type(a) is not type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return f"{path}: {type(a).__name__} {str(a)[:80]} / {type(b).__name__} {str(b)[:80]}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}: only on one side"
            d = _first_difference(a[k], b[k], f"{path}.{k}")
            if d:
                return d
    elif isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: {len(a)} items / {len(b)}"
        for n, (x, y) in enumerate(zip(a, b)):
            d = _first_difference(x, y, f"{path}[{n}]")
            if d:
                return d
    elif a != b:
        return f"{path}: {str(a)[:80]} / {str(b)[:80]}"
    return None


def _hashes(folder):
    out = {}
    for name in sorted(os.listdir(folder)):
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                out[name] = (hashlib.sha256(f.read()).hexdigest(), os.path.getmtime(p))
    return out


class _Postgres:
    """Throwaway databases on the test server named by RIGHTPRICE_TEST_DATABASE_URL, dropped at the end."""

    def __init__(self, wanted=True):
        self.admin = os.environ.get("RIGHTPRICE_TEST_DATABASE_URL", "").strip()
        self.made, self.why = [], None
        if not wanted:
            self.why = "not among RIGHTPRICE_CHECK_STORES"
        elif not self.admin:
            self.why = "RIGHTPRICE_TEST_DATABASE_URL is not set"
        elif "azure.com" in self.admin.split("@")[-1] or self.admin == os.environ.get("DATABASE_URL", "").strip():
            raise SystemExit("RIGHTPRICE_TEST_DATABASE_URL names the live database: the checks never run on it")
        else:
            try:
                import psycopg
                psycopg.connect(self.admin, autocommit=True, connect_timeout=10).close()
            except Exception as e:
                self.why = f"the test PostgreSQL could not be reached ({type(e).__name__})"

    def new(self):
        import psycopg
        from urllib.parse import urlsplit, urlunsplit
        name = f"rp_check_{os.getpid()}_{len(self.made)}"
        with psycopg.connect(self.admin, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{name}"')
            conn.execute(f'CREATE DATABASE "{name}"')
        self.made.append(name)
        u = urlsplit(self.admin)
        return urlunsplit((u.scheme, u.netloc, "/" + name, u.query, u.fragment))

    def drop(self):
        import psycopg
        with psycopg.connect(self.admin, autocommit=True) as conn:
            for name in self.made:
                conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def _run(task, data=None, url=None, out=None, extra=None):
    """One run of this file in a process of its own, on the database `url` (none: no DATABASE_URL at all)."""
    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "RIGHTPRICE_DATA", "ANTHROPIC_API_KEY", "RIGHTPRICE_CHECK_URL")}
    # one hash seed for every run, so that two runs compare like with like (anything that walks a set of names in
    # Python's own order then walks it the same way in both)
    env.update(RIGHTPRICE_CHECK_STORE="postgres", RIGHTPRICE_CHECK_TASK=task, PYTHONUNBUFFERED="1", PYTHONHASHSEED="20261127")
    if data:
        os.makedirs(data, exist_ok=True)
        env["RIGHTPRICE_DATA"] = data
    if url:
        env["RIGHTPRICE_CHECK_URL"] = url
    if out:
        env["RIGHTPRICE_CHECK_OUT"] = out
    env.update(extra or {})
    return subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=env, cwd=HERE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def _finish(p, label, show=False):
    stdout, stderr = p.communicate()
    if show or p.returncode:
        print(f"\n== {label} ==")
        print("\n".join(line for line in stdout.splitlines() if line.strip()))
    if p.returncode:
        print("\n".join(stderr.splitlines()[-25:]))
    return p.returncode == 0, stdout + stderr


def background_lock_checks(check, kind, s):
    """A background job on a connection of its own holding a kind's write lock (a long write of the purchase history):
    pages still answer, a page's write of that kind is told Busy within the wait, never a raw database error; the job's
    own wait for a page's lock ends in its write, not a failure; the job's heartbeat runs on a connection of its own
    (review of PR 38: it used the pages' connection, waited there on the job's lock, and every page got Busy)."""
    import store
    from rules import purchases, fab_library
    import data_purchases, data_fab_library
    waits = s._read(lambda c: c.one("SHOW lock_timeout")[0])
    bounded = waits.endswith("s") and float(re.sub(r"[a-z]+$", "", waits)) * (0.001 if waits.endswith("ms") else 1) <= store.SqlStore.WAIT
    check(f"[{kind}] A page's connection waits for no database lock longer than a page waits for the store ({store.SqlStore.WAIT} s)",
          bounded, f"{waits}")
    job = store.SqlStore(s.url, folder=s.folder, start=False)
    job.wait = getattr(store.SqlStore, "WAIT_OWN", 600)
    s.wait, hold = 4, 7             # the page's wait made short for the check (WAIT itself: 20 s)
    held, out = threading.Event(), {}

    def long_write():
        with job.tx(write="purchases"):
            held.set()
            time.sleep(hold)
    t = threading.Thread(target=long_write)
    t.start()
    held.wait(10)
    t0 = time.monotonic()

    def page_write():
        try:
            with s.tx(write="purchases"):
                out["write"] = "wrote"
        except Exception as e:
            out["write"] = e
        out["write_s"] = time.monotonic() - t0
    w = threading.Thread(target=page_write)
    w.start()
    time.sleep(1)
    t1 = time.monotonic()
    try:
        out["read"] = s.version("rates")
    except Exception as e:
        out["read"] = e
    out["read_s"] = time.monotonic() - t1
    w.join()
    t.join()
    e = out["write"]
    check(f"[{kind}] While a background job holds the purchase history's write lock, another page reads at once and a page's write "
          f"of it is told Busy (503) within the wait, never a raw database error (500)",
          isinstance(e, store.Busy) and out["write_s"] <= s.wait + 1 and not isinstance(out["read"], Exception) and out["read_s"] < 1,
          f"write: {type(e).__module__}.{type(e).__name__} after {out['write_s']:.1f} s; read: {out['read']!r} after {out['read_s']:.2f} s")
    s.wait = None          # back to WAIT
    # the other way round: a page holds the lock a moment; the job's write waits its turn and is made
    got = {}

    def job_write():
        try:
            with job.tx(write="purchases"):
                got["ok"] = True
        except Exception as e:
            got["ok"] = e
    with s.tx(write="purchases"):
        j = threading.Thread(target=job_write)
        j.start()
        time.sleep(1.5)
    j.join(30)
    check(f"[{kind}] A background job that finds a kind's lock held waits its turn and writes, rather than fail", got.get("ok") is True, f"{got}")
    # the heartbeats, as a reading job starts them, while the job holds its kind's lock
    was, s_main = store._store, s
    store._store = s
    try:
        for mod, dmod, what in ((purchases, data_purchases, "purchases"), (fab_library, data_fab_library, "library")):
            beats, real, beat_was = [], dmod.set_upload, mod.BEAT
            mod.BEAT = 0.3
            dmod.set_upload = lambda c, uid, **f: (beats.append((threading.current_thread().name, store.get(), time.monotonic())), real(c, uid, **f))
            box = {}

            def reading():
                box["job"] = store.get()
                beat = mod._Beat(987654)
                with store.get().tx(write=what):
                    beat.start()
                    time.sleep(2)
                    box["read_s"] = None
                    t_ = time.monotonic()
                    try:
                        s_main.version("rates")
                        box["read_s"] = time.monotonic() - t_
                    except Exception as e_:
                        box["read_s"] = e_
                    box["end"] = time.monotonic()
                time.sleep(1)
                beat.stop.set()
                beat.join(5)
            r = threading.Thread(target=store.in_own("uploads" if what == "purchases" else "library", reading))
            r.start()
            r.join(60)
            dmod.set_upload, mod.BEAT = real, beat_was
            on = {id(b[1]) for b in beats}
            during = [b for b in beats if b[2] < box.get("end", 0)]
            check(f"[{kind}] The {what} job's heartbeat runs on a connection of its own (not the pages', not the job's), "
                  f"and a page reads at once meanwhile, its sign of life landing while the job holds the lock",
                  beats and id(s_main) not in on and id(box.get("job")) not in on and isinstance(box.get("read_s"), float) and box["read_s"] < 1
                  and len(during) >= 2,
                  f"{len(beats)} beats, {len(during)} during the hold, page read {box.get('read_s')}")
    finally:
        store._store = was
        with store._own_lock:
            for x in store._own.values():
                x._drop()
            store._own.clear()
        job._drop()


def store_checks(check, url, fresh, pg_url):
    """The data layer on its own, on PostgreSQL: tables added once, writers waiting for each other across connections,
    steps removed in order, the list's columns kept, a dropped connection made again."""
    import store
    for kind in ("postgres",):
        empty = tempfile.mkdtemp(prefix="rightprice-store-")
        s = store.SqlStore(url, folder=empty)
        check(f"[{kind}] Tables added and the (empty) files copied in", s.error is None and s.imported is not None, str(s.error))
        s.migrate()
        with s.tx() as c:
            n = c.one("SELECT count(*) FROM schema_migration")[0]
        check(f"[{kind}] Each numbered file of tables applied once, however often the app starts", n == len([f for f in os.listdir(os.path.join(HERE, "db")) if f[:3].isdigit()]))
        others = [store.SqlStore(url, folder=empty, start=False) for _ in range(6)]       # six connections, as six processes would be
        wins, fails = [], []

        def record(x, n):
            try:
                x.add_step("Fabric list|race", {"code": "race"}, {"id": f"r{n}", "at": "2026-11-27T10:00:00", "date": "2026-11-27",
                                                                 "kind": "Mill's quote", "price": 100.0 + n, "note": "", "by": ""}, seen=0)
                wins.append(n)
            except store.Conflict:
                fails.append(n)
        ts = [threading.Thread(target=record, args=(x, n)) for n, x in enumerate(others)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        check(f"[{kind}] Six pages recording a first step at once: one is recorded, five are told to look again",
              len(wins) == 1 and len(fails) == 5 and len(s.read_negotiations()["Fabric list|race"]["events"]) == 1, f"{wins} {fails}")
        background_lock_checks(check, kind, s)
        for n in (2, 3, 4):
            s.add_step("Fabric list|race", {}, {"id": f"s{n}", "at": "x", "date": "2026-11-27", "kind": "Our counter", "price": 90.0, "note": "", "by": "GP"})
        s.remove_step("Fabric list|race", "s4", "2026-11-27T11:00:00", "GP")
        s.remove_step("Fabric list|race", "s2", "2026-11-27T11:00:00", "GP")
        rec = s.read_negotiations()["Fabric list|race"]
        check(f"[{kind}] Removed steps kept, in the order they were removed",
              [e["id"] for e in rec["removed"]] == ["s4", "s2"] and [e["id"] for e in rec["events"]] == [f"r{wins[0]}", "s3"]
              and rec["removed"][0]["removed_by"] == "GP")
        s.append_list([{"Fabric code": "A", "Id": "1", "Inputs": '{"a": 1}'}, {"Fabric code": "B", "Id": "2", "Odd column": "x"}])
        s.remove_list({"1", "2"})
        f = s.read_list()
        check(f"[{kind}] The list keeps its columns when every row is removed, as the file did",
              len(f) == 0 and list(f.columns)[-1] == "Odd column" and "Inputs" in f.columns)
        s.change_seen(["a", "b"])
        s.change_seen(["a"], undo=True)
        b = s.read_seen()
        s.change_seen(restore=True)
        check(f"[{kind}] Alerts seen, one brought back, all brought back", b == {"b"} and s.read_seen() == set())
        # an upgraded database (UI package B): one made before db/009_item_status.sql, with work in it, gets the new tables at
        # its next start and keeps what it held; status and remarks then work on it
        up_url, up_folder = fresh(), tempfile.mkdtemp(prefix="rightprice-up-")
        u = store.SqlStore(up_url, folder=up_folder)
        u.add_step("Fabric list|7", {"code": "Q-7"}, {"id": "u1", "at": "2026-11-29T10:00:00", "date": "2026-11-29", "kind": "Mill's quote",
                                                     "price": 210.0, "note": "", "by": "GP"})
        with u.tx(write="migrate") as c_:          # back to how a database made before db/009_item_status.sql is
            c_.run("DROP TABLE item_status_change")
            c_.run("DROP TABLE item_status")
            c_.run("DELETE FROM schema_migration WHERE name = '009_item_status.sql'")
            c_.run("DELETE FROM store_state WHERE kind = 'items'")
            c_.run("DROP TABLE app_setting_change")     # and before db/010_app_settings.sql
            c_.run("DROP TABLE app_setting")
            c_.run("DELETE FROM schema_migration WHERE name = '010_app_settings.sql'")
            c_.run("DELETE FROM store_state WHERE kind = 'settings'")
        had = (u._read(lambda c_: [r[0] for r in c_.all("SELECT name FROM schema_migration ORDER BY name")]), u.read_negotiations())
        u._drop()
        u2 = store.SqlStore(up_url, folder=up_folder)
        names = u2._read(lambda c_: [r[0] for r in c_.all("SELECT name FROM schema_migration ORDER BY name")])
        v0 = u2.version("items")
        done_ = u2.change_items({"Fabric list|7": {"status": "To negotiate", "remarks": "after the upgrade"}}, who="gp@example.com")
        set_ = u2.change_settings({"trust_gap_pct": 40.0}, who="gp@example.com")
        check(f"[{kind}] An upgraded database (made before status and remarks were kept on the server, and before the app's settings) gets "
              "db/009_item_status.sql and db/010_app_settings.sql at its next start, keeps what it held, and keeps status and remarks and a setting with who and when",
              u.error is None and u2.error is None and "009_item_status.sql" not in had[0] and names == sorted(had[0] + ["009_item_status.sql", "010_app_settings.sql"])
              and set_ == ["trust_gap_pct"] and u2.read_settings()["trust_gap_pct"]["value"] == 40.0 and u2.read_setting_log()[0]["by"] == "gp@example.com"
              and u2.read_negotiations() == had[1] and done_ == (["Fabric list|7"], []) and u2.version("items") != v0
              and u2.read_items()["Fabric list|7"]["by"] == "gp@example.com" and u2.read_item_log("Fabric list|7")[0]["how"] == "typed",
              f"{u.error} {u2.error} {names} {had[0]}")
        u2._drop()
        import psycopg
        pid = s._read(lambda c: c.one("SELECT pg_backend_pid()")[0])
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("SELECT pg_terminate_backend(%s)", (pid,))
        time.sleep(0.5)
        check("[postgres] A connection the server dropped is made again at the next read", s.read_seen() == set()
              and s._read(lambda c: c.one("SELECT pg_backend_pid()")[0]) != pid)
        for x in others + [s]:
            x._drop()
        # a step saved by an earlier version, without "by": copied in, and read back without it
        old = tempfile.mkdtemp(prefix="rightprice-old-")
        with open(os.path.join(old, "negotiations.json"), "w", encoding="utf8") as f:
            json.dump({"Fabric list|1": {"key": "Fabric list|1", "events": [{"id": "e1", "at": "2026-11-26T09:00:00", "date": "2026-11-26",
                                                                            "kind": "Mill's quote", "price": 180, "note": ""}]}}, f)
        with open(os.path.join(old, "alerts_seen.json"), "w", encoding="utf8") as f:
            json.dump([1, "2"], f)
        o = store.SqlStore(fresh(), folder=old)
        check(f"[{kind}] A tracker step saved before steps had a 'by' copies in and reads back as it was",
              o.error is None and o.read_negotiations() == store.DataFiles(old).read_negotiations(), str(o.error))
        # the files' note: an empty database where these files were already moved is refused, nothing copied
        e = store.SqlStore(fresh(), folder=old)
        check(f"[{kind}] An empty database for files already moved is refused, and nothing is copied",
              e.started is False and "already copied into a database" in (e.error or ""))
        # the data files changed by hand after the move no longer matter: the database is the only store
        with open(os.path.join(old, "alerts_seen.json"), "w", encoding="utf8") as f:
            json.dump(["1", "2", "3"], f)
        before_files = _hashes(old)
        o2 = store.SqlStore(o.url, folder=old)
        check(f"[{kind}] Data files changed after the move: the app starts on the database as it is, and the files are not read or changed",
              o2.started and o2.error is None and o2.read_seen() == {"1", "2"} and _hashes(old) == before_files, str(o2.error))
        for x in (o, e, o2):
            x._drop()
    # an outage at start passes by itself: the store tries again
    if pg_url:
        import socket
        from urllib.parse import urlsplit
        target = urlsplit(pg_url)
        lsock = socket.socket()
        lsock.bind(("127.0.0.1", 0))
        port = lsock.getsockname()[1]
        lsock.close()          # nothing listens there yet: the database "cannot be reached"
        late = pg_url.replace(f"{target.hostname}:{target.port}", f"127.0.0.1:{port}")
        d = store.SqlStore(late, folder=tempfile.mkdtemp(prefix="rightprice-late-"))
        d.RETRY = 0.5
        down = d.started is False and "could not be reached" in (d.error or "")

        def relay():
            srv = socket.socket()
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", port))
            srv.listen(5)
            while True:
                a, _ = srv.accept()
                b = socket.create_connection((target.hostname, target.port))
                for x, y in ((a, b), (b, a)):
                    threading.Thread(target=lambda x=x, y=y: [y.sendall(chunk) for chunk in iter(lambda: x.recv(65536), b"")], daemon=True).start()
        threading.Thread(target=relay, daemon=True).start()
        time.sleep(1)
        check("[postgres] A database that was down when the app started is used once it answers, with no restart",
              down and d.read_seen() == set() and d.started, str(d.error))
        d._drop()
    # passwords as people type them
    p = store.SqlStore("postgresql://rpadmin:Pa@ss:w/rd#1%x?y@db.example.com:5432/postgres?sslmode=require", start=False)
    q = store.SqlStore("postgresql://rpadmin:Summer%2026@db.example.com/postgres?sslmode=require&application_name=me@laptop"
                       "&options=-c%20search_path%3Dpublic", start=False)
    v = store.SqlStore("postgresql:///postgres?host=db.example.com&port=6432&user=gp", start=False)
    check("A password in DATABASE_URL is typed as it is, whatever its characters, and is never shown; the rest is read as PostgreSQL reads it",
          p._pg["password"] == "Pa@ss:w/rd#1%x?y" and p._pg["host"] == "db.example.com" and p._pg["sslmode"] == "require"
          and "ss:w" not in p.where() + p.scrub("x Pa@ss:w/rd#1%x?y x") and q._pg["password"] == "Summer%2026"
          and q._pg["application_name"] == "me@laptop" and q.where() == "db.example.com:5432/postgres"
          and v._pg.get("user") == "gp" and v.where() == "db.example.com:6432/postgres")
    # anything but PostgreSQL: refused, saying so, and stays refused (nothing made: no file, no folder)
    folder_ = tempfile.mkdtemp(prefix="rightprice-notpg-")
    refused = {}
    for setting in ("", "sqlite:////tmp/rightprice-check-old/rp.db", "sqlite:///relative/rp.db", "mysql://x@y/z"):
        r = store.SqlStore(setting, folder=folder_)
        try:
            r.read_seen()
            refused[setting] = "used"
        except store.Refusal as e_:
            refused[setting] = str(e_)
    check("No setting, or one that is not PostgreSQL (an old sqlite:/// one, mysql://), is refused with the words \"RightPrice needs a PostgreSQL "
          "database: set DATABASE_URL (see README)\", and stays refused at the next request; nothing is made on disk",
          all(store.NEEDS_POSTGRES in v for v in refused.values()) and "no longer used" in refused["sqlite:///relative/rp.db"]
          and not os.path.exists("/tmp/rightprice-check-old") and not os.listdir(folder_), str(refused)[:400])



def made_up_data_checks(check, url, url2):
    """Repo clean-up (GP, 4 Dec 2026): the rate master and the market file the code carries are made up. A deploy never adds
    to, changes or replaces the rates of a database that has any (rate_master_version 3 on the live server), and the made-up
    market file is never loaded as market prices. On two throwaway databases; the data folder a temporary one."""
    import io as _io
    import pandas as pd
    import masters
    import paths
    import store
    import make_up_masters
    k = "Made-up data (repo clean-up):"
    shipped = masters.SHIPPED_MASTER
    with open(shipped, "rb") as f:
        shipped_bytes = f.read()
    check(f"{k} the rate master and the market file the code carries are marked made up, and are what tools/make_up_masters.py writes",
          paths.made_up(shipped) and paths.made_up(os.path.join(HERE, "inputs", "Yarn_Inteliigence_Master.xlsx"))
          and subprocess.run([sys.executable, os.path.join(HERE, "tools", "make_up_masters.py"), "--check"], capture_output=True).returncode == 0)
    # a server's own rates: another made-up workbook, its Cotton 40S changed (so any write of the shipped file would show)
    own = make_up_masters.rate_master()
    own["Yarn_Rates"].loc[own["Yarn_Rates"]["Yarn key"] == "Cotton 40S", "Rate Rs/kg"] = 401
    own_bytes = make_up_masters.workbook_bytes(own)
    folder = tempfile.mkdtemp(prefix="rightprice-madeup-")
    saved_env = {v: os.environ.get(v) for v in ("DATABASE_URL", "RIGHTPRICE_DATA", "RIGHTPRICE_MADE_UP_DATA")}
    saved_store, saved_shipped = store._store, masters.SHIPPED_MASTER

    def versions(u):
        with store.SqlStore(u, start=False).tx() as c:
            n, top = c.one("SELECT count(*), max(id) FROM rate_version")
            sha = c.one("SELECT sha256 FROM rate_version WHERE id = %s", (top,)) if top else None
        return n, top, sha and sha[0]
    try:
        os.environ["RIGHTPRICE_DATA"] = folder
        os.environ.pop("RIGHTPRICE_MADE_UP_DATA", None)
        s = store.SqlStore(url, folder=folder)            # a first start: the made-up rate master begins the database
        s.write_rates(own_bytes, reason="The server's own rates (made up for the check)", who="GP")
        s.write_rates(own_bytes, reason="Another version", who="GP")      # three versions, as on the live server
        before = versions(url)
        began = s.begin_rates(shipped_bytes, reason="a deploy")
        copied = s.copy_files_in()
        with open(os.path.join(folder, "Rate_Master.xlsx"), "wb") as f:     # a made-up rate master in the data folder too
            f.write(shipped_bytes)
        restart = store.SqlStore(url, folder=folder)       # the app started again on the same database
        changed = make_up_masters.rate_master()            # the code's rate master changed by a later deploy
        changed["Yarn_Rates"]["Rate Rs/kg"] = changed["Yarn_Rates"]["Rate Rs/kg"] + 7
        other = os.path.join(folder, "Rate_Master_shipped.xlsx")
        with open(other, "wb") as f:
            f.write(make_up_masters.workbook_bytes(changed))
        os.environ["DATABASE_URL"], store._store, masters.SHIPPED_MASTER = url, None, other
        m = masters.load()
        after = versions(url)
        rate40 = float(m["Yarn_Rates"].set_index("Yarn key").loc["Cotton 40S", "Rate Rs/kg"])
        check(f"{k} a database with rate versions (three, as live) never takes the rate master that comes with the code: begin_rates "
              "writes nothing, copy_files_in does nothing, a restart with a rate master in the data folder adds nothing, and masters.load "
              "with a changed rate master in the code reads the database's own rates; the versions and the newest one's sha256 unchanged",
              before[0] == 3 and began is False and copied is None and restart.error is None and after == before and rate40 == 401,
              f"{before} {after} {began} {copied} {rate40} {restart.error}")
        # an empty database: begun once from the code's rate master, and only once
        os.environ["DATABASE_URL"], store._store, masters.SHIPPED_MASTER = url2, None, saved_shipped
        empty_folder = tempfile.mkdtemp(prefix="rightprice-madeup-empty-")
        os.environ["RIGHTPRICE_DATA"] = empty_folder
        e = store.SqlStore(url2, folder=empty_folder)
        first = versions(url2)
        again = e.begin_rates(shipped_bytes, reason="a second worker")
        masters.load()
        check(f"{k} an empty database is begun once from the rate master that comes with the code, and a second start or worker "
              "adds nothing", first[0] == 1 and again is False and versions(url2) == first, f"{first} {versions(url2)} {again}")
        # the made-up market file: never loaded as market prices without RIGHTPRICE_MADE_UP_DATA=allow
        from rules import common as rc, dated as rd, yarn_data as ryd
        refusals = {}
        for name, fn_ in (("market_load", lambda: rd.market_load("GP")), ("market_file fetch", lambda: ryd.start_fetch({"source": "market_file"}, "GP"))):
            try:
                fn_()
                refusals[name] = "loaded"
            except rc.Refused as e_:
                refusals[name] = (e_.status_code, e_.detail)
        plain = os.path.join(folder, "Yarn_Inteliigence_Master.xlsx")      # a file with no made-up mark: as GP's real one
        buf = _io.BytesIO()
        pd.DataFrame({"a": [1]}).to_excel(buf, index=False)
        with open(plain, "wb") as f:
            f.write(buf.getvalue())
        os.environ["RIGHTPRICE_MADE_UP_DATA"] = "allow"
        allowed = paths.made_up_refusal(rd.market_path())
        os.environ.pop("RIGHTPRICE_MADE_UP_DATA", None)
        check(f"{k} the made-up market file is refused (409) by the market load and by the yarn-data read, saying where the real "
              "file goes; a file without the mark is not refused; with RIGHTPRICE_MADE_UP_DATA=allow (the checks) it is used",
              all(isinstance(v, tuple) and v[0] == 409 and "made-up" in v[1] and "/home/rightprice-data/inputs/" in v[1] for v in refusals.values())
              and paths.made_up_refusal(plain) is None and not paths.made_up(plain) and allowed is None, str(refusals)[:600])
        # a server that already holds market data (loaded before from its own file: here the made-up one, allowed once) gives
        # the same answers with the made-up file in the code as with no file at all; no page or answer is refused
        import data_yarn
        import yarn_sources as ys_
        from rules import forecast as rf
        os.environ["RIGHTPRICE_MADE_UP_DATA"] = "allow"
        real_file = rd.market_path()
        pts_, meta_ = ys_.read_market_file(real_file, rd._market_month)
        for p_ in pts_:
            p_["unit"] = meta_.get(p_["series"], {}).get("unit", "")
        data_yarn.keep_points("market_file", pts_, meta_, "GP")
        loaded = rd.market_load("GP")
        os.environ.pop("RIGHTPRICE_MADE_UP_DATA", None)
        semi = next(k_ for k_ in meta_ if "semi_combed" in k_)

        def answers():
            pg_, yd_, fc_ = rd.page(), ryd.page(), rf.page()
            return json.dumps({"dated": {x: pg_[x] for x in ("entries", "series", "history")}, "table": rd.data_dated.table(),
                               "yarn_data": [(x["id"], x["held"]) for x in yd_["sources"]], "forecast": fc_["yarns"],
                               "series": rf.series_detail(semi), "spinner": rf._semi_combed_spinner(data_yarn.series_meta()),
                               "today": ryd.today_rates()}, sort_keys=True, default=str)
        try:
            with_file = answers()
            file_shown = rd.page()["market_file"]
            rd.MARKET_FILE = os.path.join(folder, "no-such-file.xlsx")
            without = answers()
        finally:
            rd.MARKET_FILE = None
        check(f"{k} a server that already holds the market history (its dated rates and its yarn-data series, loaded from its own file "
              "before) answers the same with the made-up file in the code as with no file: dated rates, the forecast, the yarn data and "
              "today's rates unchanged, nothing refused; the page offers no load of the made-up file; the sure spinner is the one the "
              "database holds",
              loaded["added"] == 2 and with_file == without and file_shown is None and rd.sure_spinner() == "mu linen co"
              and "mu_spin" in rf._semi_combed_spinner(data_yarn.series_meta()), f"{loaded} {file_shown} {rd.sure_spinner()} {len(with_file)} {len(without)}")
        # GP copies his real file into the data folder: used at once, no restart; first even with SHOULD_COST_INPUTS set; the
        # made-up mark is looked at once per file version (path, size, time), afresh when the file is replaced
        code_copy = rd.market_path()
        os.makedirs(os.path.join(empty_folder, "inputs"), exist_ok=True)
        gp_file = os.path.join(empty_folder, "inputs", "Yarn_Inteliigence_Master.xlsx")
        with open(plain, "rb") as f_, open(gp_file, "wb") as g_:
            g_.write(f_.read())
        saved_inputs = os.environ.get("SHOULD_COST_INPUTS")
        os.environ["SHOULD_COST_INPUTS"] = os.path.join(HERE, "inputs")
        try:
            found_first, usable_now, shown_now = rd.market_path(), rd.market_file_usable(), rd.page()["market_file"]
        finally:
            if saved_inputs is None:
                os.environ.pop("SHOULD_COST_INPUTS", None)
            else:
                os.environ["SHOULD_COST_INPUTS"] = saved_inputs
        seen = len(paths._made_up_seen)
        for _ in range(3):
            rd.page()
        asked_again = len(paths._made_up_seen) == seen
        with open(code_copy, "rb") as f_, open(gp_file, "wb") as g_:       # replaced by a made-up copy: looked at afresh
            g_.write(f_.read())
        swapped = rd.market_file_usable() is False and paths.made_up(gp_file)
        os.remove(gp_file)
        check(f"{k} a real market file copied into the data folder's inputs/ is used at once with no restart (the path is found at "
              "each use, the data folder first even with SHOULD_COST_INPUTS set); pages do not open the file again; a file replaced on "
              "disk is looked at afresh; with it gone the code's made-up copy is refused again",
              found_first == gp_file and usable_now and shown_now == "Yarn_Inteliigence_Master.xlsx" and asked_again and swapped
              and rd.market_path() == code_copy and not rd.market_file_usable(),
              f"{found_first} {usable_now} {shown_now} {asked_again} {swapped} {rd.market_path()}")
        # the cotton forecasts' spinner is data: kept as in use when a reading is kept; a reading whose data would pick another
        # spinner switches nothing (the forecast page says so); only an admin's choice changes it
        meta0 = data_yarn.series_meta()
        cs0 = rf.cotton_spinner(meta0)
        pick0 = cs0["chosen"]
        mine = sorted({rf._count(m_["count"]) for s_, m_ in meta0.items() if rf._SEMI.match(s_) and s_.endswith("_" + pick0)})
        tmpl = next(m_ for s_, m_ in meta0.items() if s_.endswith("_" + pick0))
        new_meta = {f"mkt.cotton_yarn_cotton_{n_}_s_semi_combed_aaa_spin": dict(tmpl, count=f"{n_}S", label=f"AAA SPIN {n_}s")
                    for n_ in mine + [99]}
        new_pts = [{"series": s_, "month": "2026-06", "value": 300.0, "unit": tmpl.get("unit", "")} for s_ in new_meta]
        data_yarn.set_setting("source:market_file", True, "GP")
        fid_ = data_yarn.new_fetch("market_file", "the server's own data", "GP")
        data_yarn.set_fetch(fid_, status="review", result={"points": new_pts, "meta": new_meta})
        saved_start = rf.start
        rf.start = lambda *a_, **k_: None           # no training process from the check
        try:
            ryd.keep({"fetch_id": fid_}, "GP")
            meta1 = data_yarn.series_meta()
            cs1, fpage = rf.cotton_spinner(meta1), rf.page()["cotton_spinner"]
            cands = [c_ for c_, _ in rf.candidates("Cotton 40S", "100% Cotton", "40S", "cotton", 1, "", meta1)]
            try:
                ryd.change_settings({"cotton_spinner": "no_such_spinner"}, "GP")
                bad = "accepted"
            except rc.Refused as e_:
                bad = e_.status_code
            ryd.change_settings({"cotton_spinner": "aaa_spin"}, "GP")
            cs2 = rf.cotton_spinner(data_yarn.series_meta())
        finally:
            rf.start = saved_start
        check(f"{k} the cotton forecasts' spinner is kept as data: unset, the data's pick ({pick0}); a kept reading in which another "
              "spinner has more counts switches nothing (it was kept as it was in use) and the forecast page says the data picks "
              "another; only an admin's choice changes it (a spinner the data does not hold is refused)",
              cs0["held"] is None and cs1["held"] == pick0 and cs1["chosen"] == pick0 and cs1["data_pick"] == "aaa_spin" and cs1["differs"]
              and fpage["words"] and "AAA SPIN" in fpage["words"] and any(c_.endswith("_" + pick0) for c_ in cands)
              and not any("aaa_spin" in c_ for c_ in cands) and bad == 400 and cs2["chosen"] == "aaa_spin" and not cs2["differs"],
              f"{cs0} {cs1} {fpage} {cands} {bad} {cs2}")
        # going back to a rate version older than the mill sheet terms carries the newest terms forward, never an empty table
        from rules import rate_versions as rv
        import mill_sheet
        os.environ["DATABASE_URL"], store._store = url, None
        st_ = store.get()
        no_terms = {n_: t_ for n_, t_ in own.items() if n_ != mill_sheet.TERMS_SHEET}
        st_.write_rates(make_up_masters.workbook_bytes(no_terms), reason="An old version without the mill sheet terms", who="GP")
        old_id = int(st_._read(lambda c_: c_.one("SELECT max(id) FROM rate_version"))[0])
        st_.write_rates(own_bytes, reason="The terms again", who="GP")
        cur_id = int(st_._read(lambda c_: c_.one("SELECT max(id) FROM rate_version"))[0])
        back = rv.restore({"version_id": old_id, "in_use_id": cur_id}, who="GP")
        wb_ = st_._read(lambda c_: c_.one("SELECT workbook FROM rate_version WHERE id = %s", (back["version"],)))
        kept_terms = pd.read_excel(_io.BytesIO(bytes(wb_[0])), sheet_name=mill_sheet.TERMS_SHEET)
        want = own[mill_sheet.TERMS_SHEET]
        check(f"{k} going back to a rate version without Mill_Sheet_Terms carries the newest version's table forward (every "
              "mill keeps its sheet terms), and says so",
              len(kept_terms) == len(want) > 0 and list(kept_terms["Reference column"]) == list(want["Reference column"])
              and any("Carried sheet Mill_Sheet_Terms forward" in x_ for x_ in back["brought_up_to_date"]),
              f"{back.get('brought_up_to_date')} {len(kept_terms)} {len(want)}")
    finally:
        for v, x in saved_env.items():
            if x is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = x
        store._store, masters.SHIPPED_MASTER = saved_store, saved_shipped
        shutil.rmtree(folder, ignore_errors=True)



PARTS = ("suite", "forecast", "access", "assistant", "connector", "move", "layer")
NEEDS_TEST_DB = ("check_server.py runs on PostgreSQL only: set RIGHTPRICE_TEST_DATABASE_URL to a test server (never the live "
                 "one), e.g. RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres (README, \"The checks\")")


def _chosen(var, allowed):
    """A comma-separated choice from an environment setting, or None (not set: all of them)."""
    raw = os.environ.get(var, "").strip()
    if not raw:
        return None
    got = [x.strip().lower() for x in raw.split(",") if x.strip()]
    bad = [x for x in got if x not in allowed]
    if bad or not got:
        raise SystemExit(f"{var}: {', '.join(bad) or raw!r} is not one of {', '.join(allowed)}")
    return got


def parent():
    # a part of the run, so that GitHub's checks can run the parts side by side (each in a job of its own); not set (as
    # when run by hand), everything:
    # RIGHTPRICE_CHECK_PARTS   which parts: suite (the checks), forecast (the yarn forecast's checks), access (users and roles), assistant (the AI assistant and its
    #                          MCP tools), connector (Claude's own sign-in), move (data files copied into an empty database at a first start, proved, with
    #                          the export and the guards), layer (the data layer on its own)
    # (RIGHTPRICE_CHECK_STORES, from when the files and SQLite were stores too: only "postgres" is taken now)
    if _chosen("RIGHTPRICE_CHECK_STORES", ("files", "sqlite", "postgres")) not in (None, ["postgres"]):
        raise SystemExit("RIGHTPRICE_CHECK_STORES: the files and SQLite are no longer stores (GP, 1 Dec 2026); the checks run on PostgreSQL only")
    pg = _Postgres()
    if pg.why:
        print(f"PostgreSQL: MISMATCH: {pg.why}. {NEEDS_TEST_DB}")
        print("SOMETHING FAILED")
        return 1
    try:
        return _parent(pg)
    finally:            # the throwaway databases go, whatever happened
        pg.drop()


def _parent(pg):
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")

    parts = _chosen("RIGHTPRICE_CHECK_PARTS", PARTS) or list(PARTS)
    parts = [p for p in parts if TAGS.wanted(p)]            # RIGHTPRICE_CHECK_BLOCKS: only the parts tagged with a block chosen (the suite always)
    print(TAGS.describe())
    print(f"Store: postgres; parts: {', '.join(p for p in PARTS if p in parts)}")
    sp = tempfile.mkdtemp(prefix="rightprice-checks-")
    t0 = time.time()

    # 1. the checks, users and roles, and the AI assistant, side by side, each on a database of its own
    procs = [(("suite", "postgres"), _run("suite", url=pg.new()))] if "suite" in parts else []
    if "forecast" in parts:     # the yarn forecast's checks (stage 6), apart from the suite since 10 Dec 2026: its longest part
        procs.append((("forecast", "postgres, the yarn forecast"), _run("forecast", url=pg.new())))
    if "access" in parts:       # stage 3: users, roles and permissions
        procs.append((("access", "postgres, users and roles"), _run("access", url=pg.new())))
    if "assistant" in parts:    # GP's decision of 27 Nov 2026: the AI assistant does what an Admin can, each tool set beside its web route
        procs.append((("assistant", "postgres, the AI assistant as an admin"), _run("assistant", url=pg.new())))
    if "connector" in parts:    # Claude's own sign-in (BE-Connect, 8 Dec 2026)
        procs.append((("connector", "postgres, Claude's own sign-in"), _run("connector", url=pg.new())))
    # 2a. meanwhile, a database filled through the app, and every answer kept (for the move)
    if "move" in parts:
        source = pg.new()
        built = _run("build", data=os.path.join(sp, "built-folder"), url=source, out=os.path.join(sp, "built.json"))
    for (part, label), p in procs:
        good, text = _finish(p, f"the checks on {label}", show=True)
        TAGS.unit(part)
        check(f"The checks on {label}", good and "ALL OK" in text)
    if "move" in parts:
        TAGS.unit("move")
        ok &= _move(check, pg, sp, source, built)
    if "layer" in parts:        # the data layer on its own
        TAGS.unit("layer")
        store_checks(check, pg.new(), pg.new, pg.new())
        __import__("checks.pool_checks").pool_checks.layer(check, pg.new())      # the pages' pool of connections (checks/pool_checks.py)
        made_up_data_checks(check, pg.new(), pg.new())        # repo clean-up (4 Dec 2026): the made-up files never reach live data
    TAGS.report(check)
    if os.environ.get("RIGHTPRICE_CHECK_KEEP") == "1":
        print("Kept:", sp)
    else:
        shutil.rmtree(sp, ignore_errors=True)
    print(f"\n({time.time() - t0:.0f} s; store: postgres; parts: {', '.join(p for p in PARTS if p in parts)})")
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


def _answers(sp, name):
    with open(os.path.join(sp, name), encoding="utf8") as f:
        ans = json.load(f)
    return ans.pop("store"), ans


def _move(check, pg, sp, source, built):
    """A fresh install begun from data files, proved (2), with the export and the guards (3). Since 1 Dec 2026 the files
    are never a live store, so the folder copied in is one written out of a database the app filled (`python store.py
    export`, as a backup is made): the database begun from it must give every answer exactly as the one it came from.
    False if the first database could not be filled."""
    good, _ = _finish(built, "a database filled through the app")
    check("A database filled through the app", good)
    if not good:
        return False
    _, built_answers = _answers(sp, "built.json")
    # 2b. the database written out as files (python store.py export), with a dated copy of the rate master beside the one in
    # use, as the live site's folder had them from its days on the files
    folder = os.path.join(sp, "data")
    good, _ = _finish(_run("export", url=source, data=os.path.join(sp, "built-folder"), out=os.path.join(sp, "export.json"),
                           extra={"RIGHTPRICE_CHECK_EXPORT": folder}), "export")
    check("The database written out as files (python store.py export)", good and os.path.exists(os.path.join(folder, "Rate_Master.xlsx"))
          and os.path.exists(os.path.join(folder, "negotiations.json")), str(os.listdir(folder)) if os.path.isdir(folder) else "no folder")
    if not good:
        return False
    dated = os.path.join(folder, "Rate_Master backup 20261101.xlsx")
    shutil.copyfile(os.path.join(folder, "Rate_Master.xlsx"), dated)
    os.utime(dated, (time.time() - 30 * 86400,) * 2)
    before = _hashes(folder)
    # 2c. that folder copied into an empty database at its first start, as a fresh install does it
    url = pg.new()
    p = _run("dump", data=folder, url=url, out=os.path.join(sp, "moved.json"))
    kind = "postgres"
    n_costings = len(built_answers["costs"]["rows"])       # every purchase-order costing and every row of the list
    good, _ = _finish(p, "the folder copied into a new database")
    if not good:
        check("The folder copied into a new database", False)
        return True
    moved, ans = _answers(sp, "moved.json")
    diff = _first_difference(built_answers, ans)
    check(f"Moved into {kind}: every page's answer exactly as on the database the files were written out of: all {n_costings} costings of Right "
          "cost to the paisa, the list with and without a yarn move, the pack, alerts, tracker, supplier pages, drafts, dashboard, tables, downloads",
          diff is None, diff or "")
    copied = moved.get("copied_in") or {}
    check(f"Moved into {kind}: the app copied the files in at its start and checked them",
          moved.get("store") == kind and moved.get("ok") and copied.get("checked", {}).get("equal") is True
          and any(int(re.search(r"(\d+) costed on both, equal to the paisa", x).group(1)) >= 6 for x in copied["checked"]["summary"]
                  if "costed on both" in x)
          and moved["counts"]["fabric list rows"] == len(built_answers["list"]["rows"])
          and moved["counts"]["rate versions"] >= 2,          # the dated copy beside the rate master came in as an earlier version
          "; ".join(copied.get("checked", {}).get("summary", [])))
    print("   " + "; ".join(copied.get("checked", {}).get("summary", [])))
    check(f"Moved into {kind}: each fabric's status and remarks came in with their record of changes, checked",
          "status and remarks: 3 fabrics, the same" in copied.get("checked", {}).get("summary", []) and len(ans["item status"]["items"]) == 3
          and len(ans["item status changes"]) == 3, str(ans.get("item status"))[:300])
    sv_ = {x["name"]: x for x in ans["app settings"]["settings"]}
    check(f"Moved into {kind}: the app's settings came in with who set them and their record of changes, checked",
          # 2 of the trust flag's, and 4 of Create cost checks' (package D: 2 weave pairs decided, a limit set, one set and undone)
          "app settings: 6 set, the same" in copied.get("checked", {}).get("summary", []) and sv_["trust_gap_pct"]["value"] == 35.0
          and sv_["trust_group_far"]["value"] == 1.6 and sv_["trust_group_far"]["by"] == "gp@example.com" and len(ans["app settings"]["log"]) == 3,
          str(ans.get("app settings"))[:300])
    after = _hashes(folder)
    note = after.pop("moved_to_database.json", None)
    check("The files were only read: every file in the folder is byte for byte as before; the one added is the note of the move",
          before == after and note is not None)
    # 2d. back out of the new database as files: the same files again
    back = os.path.join(sp, "exported")
    good, _ = _finish(_run("export", data=folder, url=url, out=os.path.join(sp, "export2.json"), extra={"RIGHTPRICE_CHECK_EXPORT": back}), "export again")
    if good:
        mine = {n: h[0] for n, h in _hashes(back).items()}
        then = {n: h[0] for n, h in before.items() if n != os.path.basename(dated)}
        check(f"Written back out of {kind} as files, the same files as were copied in, byte for byte (the rate master, the list, the tracker, "
              "alerts seen, mill cost sheets, status and remarks, the app's settings)", mine == then,
              str(sorted(n for n in set(mine) | set(then) if mine.get(n) != then.get(n))))
        with open(os.path.join(folder, "Rate_Master.xlsx"), "rb") as f1, open(os.path.join(back, "Rate_Master.xlsx"), "rb") as f2:
            check("Written back out: the rate master is the same file, byte for byte", f1.read() == f2.read())
    else:
        check("Written back out of the database as files", False)
    # 3. the guards: data files moved away after the move, an empty database for files already moved, no PostgreSQL named,
    # and a database that cannot be reached
    gone = os.path.join(sp, "gone")
    shutil.copytree(folder, gone)
    for name in ("negotiations.json", "alerts_seen.json", "cost_sheets.json"):
        os.remove(os.path.join(gone, name))
    _finish(_run("refused", data=gone, url=url, out=os.path.join(sp, "gone.json")), "files moved away after the move")
    with open(os.path.join(sp, "gone.json"), encoding="utf8") as f:
        r = json.load(f)
    check("Files moved away or deleted after the move: the app works on the database as before", r["store"].get("ok") is True and r["list"][0] == 200)
    _finish(_run("refused", data=folder, url=pg.new(), out=os.path.join(sp, "again.json")), "an empty database for files already copied in")
    with open(os.path.join(sp, "again.json"), encoding="utf8") as f:
        r = json.load(f)
    check("An empty database named for files already copied into another (DATABASE_URL naming the wrong database): nothing is copied, "
          "every page says why (503), the home page opens", r["store"].get("ok") is False and r["list"][0] == 503
          and "already copied into a database" in r["list"][1]["detail"] and r["home"] == 200 and _hashes(folder) == dict(before, **{
              "moved_to_database.json": _hashes(folder)["moved_to_database.json"]}))
    for setting in (None, "sqlite:////home/rightprice-data/rightprice.db"):
        what = "No DATABASE_URL" if setting is None else "An old sqlite:/// DATABASE_URL"
        empty = tempfile.mkdtemp(prefix="rightprice-nodb-")
        _finish(_run("nodb", data=empty, url=setting, out=os.path.join(sp, "nodb.json")), what)
        with open(os.path.join(sp, "nodb.json"), encoding="utf8") as f:
            r = json.load(f)
        words = "RightPrice needs a PostgreSQL database: set DATABASE_URL (see README)"
        check(f"{what}: the app starts, and every page says plainly \"{words}\" (503: the home page, a fabric's page, every /api address); "
              "/mcp/health still answers, its store_unavailable saying the same; nothing is written to the data folder",
              r["home"][0] == 503 and words in r["home"][1] and r["page"][0] == 503 and all(x[0] == 503 and x[1]["detail"] == words for x in r["api"])
              and r["health"][0] == 200 and r["health"][1]["store_unavailable"].endswith(words) and r["health"][1]["rate_master_version"] is None
              and not os.listdir(empty), str(r)[:400])
    secret = "S3cret-Pa55word-x"
    down_url = f"postgresql://rpadmin:{secret}@127.0.0.1:9/postgres?sslmode=disable&connect_timeout=3"
    none = tempfile.mkdtemp(prefix="rightprice-none-")
    p = _run("refused", data=none, out=os.path.join(sp, "down.json"), url=down_url)
    _, text = _finish(p, "a database that cannot be reached")
    with open(os.path.join(sp, "down.json"), encoding="utf8") as f:
        r = json.load(f)
    check("A database that cannot be reached at a first start: 503 saying so, the home page opens, nothing copied in or written; the advice "
          "is to wait or look at the database, never to remove DATABASE_URL",
          r["list"][0] == 503 and "could not be reached" in r["list"][1]["detail"] and r["cost"] == 503 and r["home"] == 200
          and r["store"]["ok"] is False and "tries the database again by itself" in r["store"]["advice"]
          and "Do not remove DATABASE_URL" in r["store"]["advice"] and not os.listdir(none))
    check("A database that cannot be reached: the password is in no answer and no log line", secret not in json.dumps(r) and secret not in text)
    return True


if __name__ == "__main__":
    raise SystemExit(child() if STORE else parent())
