"""Who may use RightPrice, and what each person may do (stage 3 of the rebuild; GP's decisions of 27 Nov 2026).

Switched on by the app setting RIGHTPRICE_ADMINS: the sign-in addresses of the first admins, separated by commas. Without
it the app behaves as before: everyone signed in may use everything, and /api/me says permissions are off.

With it:
- a person is let in only once an admin has added them (Users and roles, under the user icon), with one of four roles.
  The admins named in the setting are always let in as Admin, whether or not they are in the list;
- every address the server answers needs a permission (ROUTES below: page:<name> to see, do:<action> to change),
  checked in one place (server.py, AccessGate) before the request reaches its route. An address with no permission
  assigned is refused to everyone, and check_server.py fails while one exists, so a later stage cannot forget one;
- a request with no sign-in is refused, never treated as an admin; a person not added is told so (403).

What a page's tick does, and does not do. Actions (do:) are strict: a role without one cannot do it anywhere. A page
(page:) decides whether the role can open that page; it is not a way to keep figures secret. An address that several
pages read is open to a role that has any of them (so unticking one page never breaks another), and the drop-down lists
every screen loads (/api/meta) carry the yarn master with its rates for anyone let in. PAGE_USES lists what each page
reads; the admin page says per page what unticking it hides and what still reaches the role.

The person comes from one value only: X-MS-CLIENT-PRINCIPAL-NAME, as Azure App Service's sign-in sets it, or, when it is
absent, the preferred_username or upn claim of X-MS-CLIENT-PRINCIPAL. Microsoft ("Work with user identities in
AuthN/AuthZ", read 27 Nov 2026) says requests from outside cannot set these headers, and calls the name "a human-readable
name ... such as an email address or user principal name"; it does not say which for personal or guest accounts. A
personal Microsoft account may arrive as "live.com#name@example.com": that prefix is dropped, nothing else is. People are
known by that value, lower case. On Azure (WEBSITE_SITE_NAME set) the headers are trusted only while App Service sign-in
is on (WEBSITE_AUTH_ENABLED, which App Service sets); off Azure anyone can send them, so on a laptop leave
RIGHTPRICE_ADMINS unset.

The MCP token (RIGHTPRICE_MCP_TOKEN, server.py McpGate) is its own fixed role, "AI assistant" (ASSISTANT_ALLOWED). GP's
decision of 27 Nov 2026: it holds the Admin role's permissions, so through it an assistant can do everything an Admin
can in the app, user admin included. Each of its tools names the address it mirrors (mcp_server.py) and goes through
assistant_refusal() with that address's permission before it runs; every change it makes is recorded as "AI assistant".
It is a fixed role in code, not changed on the admin page; switching the token off (the app setting) is how it is cut off.
Claude's own sign-in (BE-Connect, 8 Dec 2026) is the other way in: a person on this list allows Claude, and the tools then
act as that person (assistant_caller, person_caller): only their role's permissions, read again at every request, and
their changes recorded as "<name> via Claude". Without the token setting that way is off too (one switch for all Claude
access), and it needs permissions on.

Each person's own marks (Status and Remarks in Right cost, saved searches, Library lists) stay in their browser in this
stage; moving them to the server is a separate choice for GP.
"""
import base64
import contextvars
import json
import os
import re
import sys
import threading
import time

import data_users
import store
from rules.common import Refused

ADMINS_ENV = "RIGHTPRICE_ADMINS"
ADMIN, RATES, BUYER, VIEWER = "Admin", "Rates editor", "Buyer", "Viewer"
ROLES = [ADMIN, RATES, BUYER, VIEWER]
ASSISTANT = "AI assistant"

PUBLIC = "open to anyone"                   # the shell's files, and /api/me (which says who you are and what you may do)
SHELL = "the shell"                         # the shell page: refused only for what needs no database; its data is guarded
MEMBER = "anyone let in"                    # the lists for the drop-downs, where the data is kept

# every permission, in the order the admin page shows them:
# (key, what it is, what a refusal says the role may not do, for a page: what unticking it hides and what still shows)
PERMISSIONS = [
    ("page:dashboard", "Home: Dashboard", "see the Dashboard",
     "Unticked, the Dashboard (the home page) shows a notice instead. Its figures still reach the role elsewhere: the "
     "fabric list and quote alerts in Right cost and Bulk upload, the tracker in Right cost, the supplier list and pages "
     "under Purchases, the cotton prices on Market prices and the mill rate card on Rates and settings."),
    ("page:rightcost", "Right cost: the list, each fabric's page, Purchases > Supplier (the supplier list and pages), the tracker's steps and quote alerts (to look at)", "see Right cost",
     "Unticked, Right cost, the fabric pages, the supplier list and the supplier pages are not offered. Quote alerts still show on the "
     "Dashboard; fabric-list rows in Bulk upload, Compare and the negotiation pack; purchase orders summed by fabric "
     "type and by supplier on the Dashboard."),
    ("page:cost", "Create cost and Compare (cost a fabric; download its cost sheet)", "cost a fabric",
     "Unticked, Create cost and Compare are not offered. Right cost's fabric pages still cost a fabric (with the rates it "
     "uses), and the drop-down lists every screen loads still carry the yarn rates."),
    ("page:list", "Right cost's uploads (the Calculator): the template, the uploads kept and their files, the fabric list's rows (to look at)", "see Right cost's uploads",
     "Unticked, the template and the uploads' files are not offered (Right cost itself still shows the rows, for a role that has it). "
     "The rows still show on the Dashboard, in Compare and in the negotiation pack."),
    ("page:pack", "Negotiation pack", "make a negotiation pack",
     "Unticked, the negotiation pack is not offered. Its rows still show in Right cost and Bulk upload."),
    # IA v3 part E7 (GP, 9 Dec 2026): Market prices and Rates and settings, each its own permission
    ("page:prices", "Market prices: yarn, cotton and exchange rates (to look at)", "see the market prices",
     "Unticked, Market prices (Yarn prices, Cotton prices, Exchange rates) is not offered. Rates and settings stays, for a "
     "role that has it. The yarn master with its rates still reaches every role let in (the drop-down lists every screen "
     "loads); the Dashboard shows the cotton price by year; Create cost and Right cost show every rate a costing uses."),
    ("page:rates", "Rates and settings: mill rate card, freight charges, calculation settings (to look at)", "see the rates and settings",
     "Unticked, Rates and settings (Mill rate card's Rate card, Freight charges, Calculation settings) is not offered. "
     "Market prices stays, for a role that has it. The Dashboard still shows the mill rate card's print and quantity "
     "terms and the order size slabs; Create cost and Right cost show every rate a costing uses. Mill cost sheets has "
     "its own tick."),
    ("page:costsheets", "Rates and settings: Mill rate card > Mill cost sheets (to look at)", "see the mill cost sheets",
     "Unticked, Mill cost sheets is not offered. No other page shows the mills' sheets; a draft that was applied shows "
     "in the Rate card's Basis."),
    # stage 2: the purchase history
    ("page:groups", "Fab groups: the list of groups, each group's page, and a fabric's price over time (to look at)", "see the Fab groups",
     "Unticked, the Fab groups list and pages are not offered. A fabric's price over time (with its group's purchases) "
     "still opens from Right cost for a role that has Right cost, and Right cost still shows each fabric's Fab group."),
    ("page:purchase_files", "Purchase files: the uploads of purchase-order files and what each held (to look at)", "see the purchase files",
     "Unticked, Purchase files is not offered. The purchase history the files filled still shows in Right cost and on the "
     "Fab group pages."),
    # the Fab library (GP, 28 Nov 2026): the PLM fabric code list
    ("page:fab_library", "Fab library: every code of the PLM fabric code list with its construction, Fab group and purchases (to look at)",
     "see the Fab library",
     "Unticked, the Fab library is not offered. The construction it gives still shows in Right cost, on the Fab group pages and "
     "in a fabric's price over time."),
    ("page:purchase_lines", "Purchase lines: every line of the purchase files, filtered and downloaded (to look at)", "see the purchase lines",
     "Unticked, Purchase lines is not offered. The lines that count still show in the price popup, on the Fab group pages and in Right "
     "cost; the others in the price popup and on the Fab group pages."),
    # stage 6: the yarn forecast and the budget view
    ("page:forecast", "Market prices: Yarn prices > Yarn forecast (its backtest report and settings) and Fabric cost ahead, and the "
     "price sources on Bring in prices (to look at)", "see the yarn forecast",
     "Unticked, Yarn forecast and Fabric cost ahead are not offered. Nothing else shows the forecast: today's should-cost never rests on it."),
    # part F2 (GP, 3 Dec 2026): what the Negotiation desk agreed, to buy
    ("page:plan_purchases", "Purchases > Plan purchases: the fabrics agreed on the Negotiation desk, one row per fabric code and mill (to look at)",
     "see Plan purchases", "Unticked, Plan purchases is not offered. An agreed row still shows as Agreed on Right cost's Negotiation desk."),
    ("page:users", "Users and roles (this page)", "see who may use RightPrice", ""),
    ("do:edit_rates", "Edit rates: rate tables and every mill's rate card, yarn and cotton prices, Bring in prices, exchange rates, order types, and Right cost's \"Tool unsure\" thresholds (an admin's alone)", "edit rates", ""),
    ("do:apply_drafts", "Apply mill cost sheet drafts to the rate master (an admin's alone)", "apply mill cost sheet drafts", ""),
    ("do:upload", "Upload and change: mill sheets, Add to list, update or remove list rows, mill cost sheets", "upload or change the fabric list and mill cost sheets", ""),
    ("do:record_steps", "Record and remove negotiation steps in the tracker, and set a fabric's status and remarks in Right cost",
     "record or remove negotiation steps, or change a fabric's status and remarks", ""),
    ("do:mark_seen", "Mark quote alerts seen for everyone, or bring them back", "mark quote alerts seen", ""),
    ("do:draft", "Draft messages to mills (e-mail and WhatsApp; nothing is sent)", "draft messages to mills", ""),
    ("do:upload_purchases", "Upload purchase-order files, load the one that came with the code, and settle what a file and the purchase "
     "history disagree on (an admin action)", "upload purchase files", ""),
    ("do:purge_purchases", "Delete for good the purchase lines of the series not kept (after a dry run and a backup; GP, 1 Dec 2026): "
     "an admin's alone, and only with user roles on", "delete purchase lines for good", ""),
    ("do:merge_groups", "Merge two Fab groups, or undo a merge (an admin action)", "merge Fab groups", ""),
    ("do:upload_fab_library", "Upload the PLM fabric code list to the Fab library (an admin action: the purchase history is grouped and "
     "costed again on it)", "upload the PLM fabric code list", ""),
    ("do:yarn_data", "Read the public yarn price sources, keep or discard what was read, train the yarn forecast, and change its "
     "settings: each source's switch, each fibre's scope, the price sites (an admin action)", "read yarn price sources or change the forecast's settings", ""),
    # part F2 (GP, 3 Dec 2026): an admin's alone, and only with user roles on (as the purge)
    ("do:clear_uploads", "Clear Right cost's uploads: their rows go for good (an admin's alone, and only with user roles on)",
     "clear Right cost's uploads", ""),
    ("do:agree", "Mark a Negotiation desk row Agreed, and move it to Plan purchases (an admin's alone, and only with user roles on)",
     "mark a negotiation Agreed", ""),
    ("do:calculator_settings", "Change the Calculator's settings: the price basis (Ex-mill + freight, or C2FO), the C2FO %, and who sees "
     "the Negotiation desk and its pages (an admin's alone, and only with user roles on)", "change the Calculator's settings", ""),
    # part P2 (the gap study's row 13, 4 Dec 2026): an admin's alone, and only with user roles on (as Clear)
    ("do:restore_rates", "Go back to an earlier version of the rate master (Rate tables, Mill rate card, Calculation settings): it becomes "
     "the rates in use again, as a new version, the one before kept (an admin's alone, and only with user roles on)",
     "go back to an earlier version of the rates", ""),
    # Right cost per person (part H4, GP 12 Dec 2026): not FIXED, so GP can tick it for any role (D3); Admin has it
    ("do:see_everyone", "See everyone's Right cost: every person's lines and uploads, the desk rows that mix people's lines, and the "
     "'Uploaded by' filter", "see everyone's Right cost", ""),
    # GP, 15-16 Dec 2026: an admin's alone, and only with user roles on; one click, no record kept (rules/delete_forever.py)
    ("do:delete_forever", "Delete forever: Right cost lines, mills' rate cards with their versions, uploads, tracker steps, purchase "
     "files, people, old rate versions, mills' yarn sheets and added yarn web sites (never Standard, never the rates in use, "
     "never the last admin; an admin's alone, and only with user roles on)",
     "delete anything forever", ""),
    # GP, 17 Dec 2026: an Admin shares chosen Right cost lines with any person, to look at only (rules/line_share.py)
    ("do:share_lines", "Share Right cost lines with people, to look at (an admin's alone)", "share Right cost lines with people", ""),
    ("do:manage_users", "Add people, change their role, switch them off, change what each role may do", "change who may use RightPrice", ""),
]
LABEL = {k: label for k, label, _, _ in PERMISSIONS}
VERB = {k: verb for k, _, verb, _ in PERMISSIONS}
ALL = [k for k, _, _, _ in PERMISSIONS]
FIXED = {"page:users", "do:manage_users", "do:delete_forever", "do:purge_purchases", "do:clear_uploads", "do:agree", "do:calculator_settings", "do:restore_rates"}     # Admin's alone; not given to another role on the admin page
FIXED = FIXED | {"do:share_lines"}                  # GP, 17 Dec 2026: sharing Right cost lines to look at is an admin's alone
FIXED = FIXED | {"do:edit_rates", "do:apply_drafts"}     # GP, 17 Dec 2026 ("Every rate edit"): every rate edit is an admin's alone
_PAGES = {k for k in ALL if k.startswith("page:")} - FIXED
DEFAULTS = {                                         # GP, 27 Nov 2026
    ADMIN: set(ALL),                                 # everything, users included (always: not changed on the page)
    RATES: set(ALL) - FIXED - {"do:see_everyone"},   # no rate edits nor drafts (GP, 17 Dec 2026: an admin's alone); no user admin; own Right cost (H4)
    BUYER: _PAGES | {"do:upload", "do:record_steps", "do:mark_seen", "do:draft"},   # every page, uploads, steps, drafts
    VIEWER: set(_PAGES) - {"page:rates", "page:costsheets"},   # read only; no Rates and settings (IA v3, GP's answer 34)
}
# GP's answer 37 (IA v3, 9 Dec 2026): page:rates is new. A role with no saved choice of its own for it follows its saved
# choice for page:prices (which opened these pages before), the Viewer left out; worked out here, nothing written.
FOLLOWS = {"page:rates": "page:prices"}
FOLLOW_NOT = {VIEWER}
GRID_NOTE = ("A page's tick decides whether this role can open that page. It is not a way to keep figures secret: an "
             "address several pages read stays open to a role that has any of them, so that unticking one page never breaks "
             "another, and the drop-down lists every screen loads carry the yarn rates for anyone let in. Each page says what "
             "unticking it hides. Actions are strict: a role without one cannot do it anywhere.")

# every address the server answers, and the permission it needs: one, or a tuple of pages any of which opens it (an
# address several pages read). "METHOD /path" as the route is written in server.py ("* /path" for every method,
# "WS /path" for a web socket, "MOUNT /" for the static files). A later stage adds its addresses here; check_server.py
# fails while any address of the app is missing.
ROUTES = {
    "MOUNT /": PUBLIC,                       # the shell's scripts, styles and icons: no data in them
    "GET /rightcost": PUBLIC,                # a redirect to the shell (to #rightcost, or the # part asked for)
    "GET /classic": PUBLIC,                  # the earlier Streamlit screens are retired (stage 4): a bookmark leads to /
    "GET /classic/{path:path}": PUBLIC,
    "GET /api/me": PUBLIC,
    "GET /": SHELL,                          # the shell, with every page in it: no data, no database
    "GET /openapi.json": MEMBER,
    "GET /api/store": MEMBER,
    "GET /api/meta": MEMBER,                 # the drop-down lists every screen loads first (the yarn master with its rates)
    "GET /api/dashboard": "page:prices",     # Yarn prices sets the master against the market from it (the Dashboard page reads /api/insights)
    "GET /api/insights": "page:dashboard",
    "GET /api/negotiations/summary": "page:dashboard",
    "GET /api/costs": "page:rightcost",
    "GET /api/costs/status": "page:rightcost",          # track 5: whether the costings are being brought up to date (the shell asks it off Right cost)
    "POST /api/costs/recalculate": "page:rightcost",      # GP, 17 Dec 2026: the refresh button (changes no data)
    "POST /api/costs/download": "page:rightcost",
    "GET /api/negotiations": "page:rightcost",
    "GET /api/item-status": "page:rightcost",           # each fabric's status and remarks, kept on the server
    "GET /api/app-settings": "page:rates",              # the trust flag's thresholds (Rates and settings > Calculation settings)
    "GET /api/item-status/log": "page:rightcost",
    # the Dashboard's firm rupees above the range by supplier; Purchases > Supplier's list (part F1, moved from Right cost)
    "GET /api/suppliers": ("page:dashboard", "page:rightcost"),
    "GET /api/supplier": "page:rightcost",
    "GET /api/alerts": ("page:rightcost", "page:dashboard"),         # the Dashboard shows the alerts first
    "POST /api/cost": ("page:cost", "page:rightcost"),               # Right cost's Costing and Negotiation tabs cost the fabric
    "POST /api/cost-sheet": "page:cost",
    "POST /api/list": ("page:dashboard", "page:cost"),  # the Dashboard's panels, and Compare's choice of fabrics
    "POST /api/list/download": "page:list",
    "GET /api/template": "page:list",
    "POST /api/bulk": "page:list",           # costs a filled template and gives the results back; keeps nothing
    "POST /api/bulk-download": "page:list",
    "POST /api/pack": "page:pack",
    "GET /api/table/{sheet}": ("page:prices", "page:rates"),      # Market prices' tables and the Rate card's, Calculation settings' (IA v3)
    "GET /api/cotton": "page:prices",
    "GET /api/costsheet": "page:costsheets",
    "GET /api/costsheet/template": "page:costsheets",
    "GET /api/users": "page:users",
    "PUT /api/table/{sheet}": "do:edit_rates",
    "PUT /api/tables": "do:edit_rates",              # D1 (11 Dec 2026): a sheet's one Save, several tables in one rate version
    "POST /api/cotton": "do:edit_rates",
    "POST /api/intake/file": "do:edit_rates",        # Bring in prices: each step leads to an addition to the rate master
    "POST /api/intake/link": "do:edit_rates",
    "POST /api/intake/api": "do:edit_rates",
    "POST /api/intake/map": "do:edit_rates",
    "POST /api/intake/add": "do:edit_rates",
    "GET /api/cost-checks": "do:edit_rates",          # UI package D: Create cost checks (weave merges, limits): admin and rates editor
    "POST /api/cost-checks/weave": "do:edit_rates",
    "POST /api/cost-checks/limits": "do:edit_rates",
    "POST /api/cost-checks/undo": "do:edit_rates",
    "GET /api/dated-rates": "page:prices",           # stage 5: dated yarn rates, on the Yarn prices page
    "GET /api/dated-rates/market": "page:prices",    # what the market history would give (only read)
    "POST /api/dated-rates": "do:edit_rates",
    "POST /api/dated-rates/remove": "do:edit_rates",
    "POST /api/dated-rates/market": "do:edit_rates",
    "POST /api/intake/add-dated": "do:edit_rates",   # Bring in prices: the reviewed rows as dated yarn rates
    "POST /api/costsheet/apply": "do:apply_drafts",
    "POST /api/save": "do:upload",
    "POST /api/list/add": "do:upload",
    "POST /api/list/upload": "do:upload",
    "POST /api/list/remove": "do:upload",
    "DELETE /api/saved/{saved_id}": "do:upload",
    "POST /api/costsheet/upload": "do:upload",
    "POST /api/costsheet/remove": "do:upload",
    "POST /api/negotiations/event": "do:record_steps",
    "POST /api/negotiations/remove": "do:record_steps",
    "POST /api/item-status": "do:record_steps",
    "POST /api/app-settings": "do:edit_rates",          # an admin or a rates editor
    "POST /api/alerts/seen": "do:mark_seen",
    "POST /api/draft": "do:draft",
    "POST /api/users/add": "do:manage_users",
    "POST /api/users/change": "do:manage_users",
    "POST /api/users/permissions": "do:manage_users",
    # stage 2: the purchase history and Fab groups (an upload and a merge are admin actions: Admin and Rates editor)
    "GET /api/purchases/status": "page:groups",
    "GET /api/purchases/history": ("page:groups", "page:rightcost"),     # the price popup: from a Fab group page, and from Right cost
    "GET /api/groups": "page:groups",
    "GET /api/groups/similar": "page:cost",      # Create cost's "Paid for similar cloth" (read only)
    "GET /api/groups/{code}": "page:groups",
    "GET /api/purchases/uploads": "page:purchase_files",
    "GET /api/purchases/uploads/{upload_id}": "page:purchase_files",
    "GET /api/purchases/skipped/{upload_id}": "page:purchase_files",
    "POST /api/purchases/upload": "do:upload_purchases",
    "GET /api/purchases/purge": "page:purchase_files",            # the dry run of deleting the series not kept (GP, 1 Dec 2026): reads only
    "POST /api/purchases/purge": "do:purge_purchases",            # an admin's alone, and refused while user roles are off (server.py)
    "GET /api/purchases/purge/backup/{backup_id}": "do:purge_purchases",
    "GET /api/purchases/plm-missing": "page:fab_library",          # the purchase codes the Fab library lacks (an Excel for GP)
    "GET /api/purchases/samples": "page:groups",                   # samples against bulk and should-cost (GP, 1 Dec 2026)
    # freight rates by lane (GP, 1 Dec 2026): read with Rates and settings (Freight charges), changed by an admin or a rates editor
    "GET /api/freight-rates": "page:rates",
    "GET /api/freight-rates/template": "page:rates",
    "POST /api/freight-rates": "do:edit_rates",
    "POST /api/freight-rates/location": "do:edit_rates",
    "POST /api/freight-rates/upload": "do:edit_rates",
    "GET /api/purchases/costing": ("page:purchase_files", "page:rightcost", "page:dashboard"),     # the brain: how far the costing of every purchase is
    "POST /api/purchases/read-again": "do:upload_purchases",             # uploads read before every line was stored, read again
    "POST /api/purchases/disagreements": "do:upload_purchases",          # settle what a file and the history disagree on
    "POST /api/purchases/price-check": "do:upload_purchases",            # count a price held apart to check in SAP, or hold it again
    "POST /api/groups/merge": "do:merge_groups",
    "POST /api/groups/unmerge": "do:merge_groups",
    # the Fab library: the PLM fabric code list (an upload is an admin action: Admin and Rates editor, as purchase files)
    "GET /api/fab-library": "page:fab_library",
    "GET /api/fab-library/search": "page:fab_library",
    "GET /api/fab-library/code/{code}": "page:fab_library",
    "GET /api/fab-library/uploads/{upload_id}": "page:fab_library",
    "POST /api/fab-library/upload": "do:upload_fab_library",
    # every purchase line (GP, 28 Nov 2026); the table of order types and the exchange rates are changed by a rates editor or an admin
    "GET /api/purchases/lines": "page:purchase_lines",
    "GET /api/purchases/lines/download": "page:purchase_lines",
    "GET /api/purchases/order-types": "page:purchase_lines",
    "GET /api/purchases/orders": "page:purchase_lines",            # Order › Order group (Dec 11 J12)
    "GET /api/purchases/orders/download": "page:purchase_lines",
    "POST /api/purchases/order-types": "do:edit_rates",
    "GET /api/fx-rates": "page:prices",
    "POST /api/fx-rates": "do:edit_rates",
    "POST /api/fx-rates/import": "do:edit_rates",        # a table of rates brought in as it is (the RBI monthly averages)
    "GET /api/fx-daily": "page:prices",                  # GP, 17 Dec 2026: the daily FBIL rates, the switches, the last fetches
    "POST /api/fx-daily/settings": "do:edit_rates",      # the two switches (an admin's alone, as every rate edit)
    "POST /api/fx-daily/fetch": "do:edit_rates",         # Fetch now
    "GET /api/market": "page:prices",                    # GP, 17 Dec 2026 (stage 3): Market prices > Dashboard, the bell's Market today
    "GET /api/market/changes": "page:prices",            # GP, 18 Dec 2026: the bell's Market changes
    "GET /api/cotton-sites": "page:prices",              # Cotton > Bring in prices: the sites read every day
    "POST /api/cotton-sites/switch": "do:edit_rates",    # a site's on/off (an admin's alone, as every rate edit)
    "POST /api/cotton-sites/read": "do:edit_rates",      # Read now
    "POST /api/cotton-sites/decide": "do:edit_rates",    # a reading kept (into the cotton prices) or discarded
    # stage 6: the yarn forecast (reading a source, keeping it, training and the settings are admin actions: Admin and
    # Rates editor); our mills' and a price site's prices are yarn prices: Edit rates
    "GET /api/forecast": "page:forecast",
    "GET /api/forecast/status": "page:forecast",
    "GET /api/forecast/series": "page:forecast",
    "GET /api/forecast/report": "page:forecast",
    "GET /api/forecast/report/download": "page:forecast",
    "GET /api/budget/choices": "page:forecast",
    "POST /api/budget": "page:forecast",             # costs the fabrics asked for on the forecast; keeps nothing
    "GET /api/yarn-data": "page:forecast",
    "GET /api/yarn-data/settings": "page:forecast",
    "GET /api/yarn-data/fetch/{fetch_id}": "page:forecast",
    "GET /api/yarn-data/prices": "page:forecast",
    "POST /api/forecast/train": "do:yarn_data",
    "POST /api/yarn-data/settings": "do:yarn_data",
    "POST /api/yarn-data/fetch": "do:yarn_data",
    "POST /api/yarn-data/keep": "do:yarn_data",
    "POST /api/yarn-data/discard": "do:yarn_data",
    "POST /api/yarn-data/prices": "do:edit_rates",
    "POST /api/yarn-data/prices/remove": "do:edit_rates",
    # part F2 (GP, 3 Dec 2026): Right cost is the Calculator; the Negotiation desk; Plan purchases (under Purchases)
    "GET /api/calculator": ("page:rightcost", "page:list", "page:plan_purchases"),     # Right cost's tiles and mills; the Uploads page's list; Plan purchases asks whether it is shown yet
    "GET /api/calculator/template": ("page:rightcost", "page:list"),
    "GET /api/calculator/uploads/{upload_id}/file": "page:list",
    "POST /api/calculator/download": "page:rightcost",
    "POST /api/calculator/whatif": "page:rightcost",            # works figures out; keeps nothing
    "POST /api/calculator/check": "do:upload",                  # Check the file: keeps nothing, but only someone who may upload checks
    "POST /api/calculator/upload": "do:upload",
    "POST /api/calculator/clear": "do:clear_uploads",           # an admin's alone, and refused while user roles are off (server.py)
    "GET /api/calculator/clear/backups": "do:clear_uploads",    # the backups of uploads cleared (the security review of 3 Dec 2026)
    "GET /api/calculator/clear/backups/{backup_id}": "do:clear_uploads",
    "GET /api/desk": "page:rightcost",
    "GET /api/desk/log": "page:rightcost",
    "POST /api/desk/change": "do:record_steps",
    "POST /api/desk/draft": "do:draft",
    "POST /api/desk/agree": "do:agree",                         # an admin's alone, and refused while user roles are off (server.py)
    "GET /api/calculator/settings": "page:list",                # Uploads shows the settings (each page states the basis from GET /api/calculator)
    "POST /api/calculator/settings": "do:calculator_settings",  # an admin's alone, and refused while user roles are off
    "GET /api/plan": "page:plan_purchases",
    "GET /api/plan/download": "page:plan_purchases",
    # part F2 stage two (iFactory v2): the What-if's reference indexes, a fabric's mill break-up, Mills' conversion by construction
    "GET /api/calculator/indexes": "page:rightcost",
    "POST /api/calculator/indexes": "do:edit_rates",             # a reference index and its readings are rates: who edits rates adds them
    "POST /api/calculator/indexes/reading": "do:edit_rates",
    "POST /api/calculator/indexes/reading/remove": "do:edit_rates",     # a reading typed wrong taken out (kept, marked removed; audited)
    "GET /api/calculator/breakup": "page:rightcost",
    "POST /api/calculator/breakup": "do:record_steps",           # the mill's own break-up, as a negotiation step is recorded
    "GET /api/calculator/conversion": "page:rightcost",
}

# what each page reads (the addresses with a page's permission or MEMBER's), from the screens' own code: web/pages/<page>.js
# (each page of the shell, with what it uses of web/pages/common.js and the drop-down lists every page loads first),
# web/rightcost.js, web/shell-base.js and web/pages/rightcost-*.js (Right cost), web/access.js (this page).
# check_server.py compares this with the addresses each page's code calls, both ways, and checks that each page's
# permission opens every address on its list, so unticking another page cannot break it.
PAGE_USES = {
    "page:dashboard": ["GET /api/meta", "GET /api/insights", "POST /api/list", "GET /api/alerts", "GET /api/negotiations/summary", "GET /api/suppliers"],
    "page:rightcost": ["GET /api/costs", "GET /api/costs/status", "POST /api/costs/recalculate", "GET /api/negotiations", "GET /api/alerts", "POST /api/cost", "GET /api/supplier", "GET /api/suppliers",
                       "GET /api/item-status", "GET /api/item-status/log",
                       "GET /api/check-inputs", "GET /api/check-inputs/line",       # Check the inputs (rules/check_inputs.py, GP 16 Dec 2026)
                       "POST /api/costs/download", "GET /api/purchases/history",
                       # part F2: the Calculator and the Negotiation desk (web/pages/calculator.js, web/pages/desk.js)
                       "GET /api/calculator", "GET /api/calculator/template",
                       "POST /api/calculator/download", "POST /api/calculator/whatif", "GET /api/desk", "GET /api/desk/log",
                       "GET /api/calculator/indexes", "GET /api/calculator/breakup",         # stage 2: the price popup (web/purchases.js)
                       # part P2 (rules/fabric_detail.py): a fabric's cost lines, every mill's quote, the cost-group columns
                       "GET /api/costs/lines", "GET /api/costs/quotes", "GET /api/costs/groups",
                       "GET /api/costs/template",          # IA v3 part G9: List view's quote template columns
                       "GET /api/costs/brief"],         # part P1: a fabric's brief on should-cost + freight, the ladder's own
    "page:cost": ["GET /api/meta", "POST /api/cost", "POST /api/cost-sheet", "POST /api/list", "GET /api/groups/similar"],     # Create cost and Compare
    # part F2: Right cost > Quote uploads (web/pages/uploads.js): the uploads kept, their files, the template, the rows as uploaded
    "page:list": ["GET /api/meta", "GET /api/calculator", "GET /api/calculator/template", "GET /api/calculator/uploads/{upload_id}/file",
                  "POST /api/list/download", "GET /api/calculator/settings"],
    "page:pack": ["GET /api/meta", "POST /api/pack"],
    "page:prices": ["GET /api/meta", "GET /api/table/{sheet}",
                    "GET /api/yarn-prices", "GET /api/yarn-prices/{month}/template",   # Yarn prices by month (GP, 14 Dec 2026)
                    "GET /api/dated-rates", "GET /api/dated-rates/market",          # stage 5: web/dated.js on Yarn prices
                    "GET /api/fx-rates",                                            # Market prices > Exchange rates (GP, 28 Nov 2026)
                    "GET /api/fx-daily",                                            # the daily FBIL rates (GP, 17 Dec 2026)
                    "GET /api/market", "GET /api/cotton-sites",                     # the Dashboard, Cotton's sites (stage 3)
                    "GET /api/market/changes",                                      # the bell's Market changes (GP, 18 Dec 2026)
                    "GET /api/blend-yarns"],      # Blend yarns (3 Dec 2026): the fibre factors, under ⋮ on Yarn prices
    # IA v3 part E7: Rates and settings (web/pages/ratecard.js, freight.js, settings.js and rates-shared.js)
    "page:rates": ["GET /api/meta", "GET /api/table/{sheet}",
                   "GET /api/app-settings",                                        # Calculation settings > Tool unsure
                   "GET /api/freight-rates", "GET /api/freight-rates/template",    # Freight charges (GP, 1 Dec 2026)
                   "GET /api/rates/versions",                                      # part P2: last saved by/when, earlier versions
                   "GET /api/mill-cards", "GET /api/mill-cards/{key}", "GET /api/mill-cards/{key}/versions"],          # IA v3 part F: a rate card per mill (Rate card's Mill picker)
    "page:costsheets": ["GET /api/meta", "GET /api/costsheet", "GET /api/costsheet/template"],
    "page:users": ["GET /api/users"],
    "page:plan_purchases": ["GET /api/meta", "GET /api/calculator", "GET /api/plan", "GET /api/plan/download"],     # part F2 (web/pages/plan.js)
    # stage 2 (web/purchases.js): the Fab group pages and the price popup; the purchase files page
    "page:groups": ["GET /api/groups", "GET /api/groups/{code}", "GET /api/purchases/history", "GET /api/purchases/samples"],
    "page:purchase_files": ["GET /api/purchases/uploads", "GET /api/purchases/uploads/{upload_id}", "GET /api/purchases/skipped/{upload_id}", "GET /api/purchases/purge"],
    # the Fab library (web/library.js)
    "page:fab_library": ["GET /api/fab-library", "GET /api/fab-library/search", "GET /api/fab-library/code/{code}", "GET /api/fab-library/uploads/{upload_id}",
                         "GET /api/purchases/plm-missing"],
    # every purchase line (web/purchases.js); the exchange rates on Prices (web/pages/fx.js)
    "page:purchase_lines": ["GET /api/purchases/lines", "GET /api/purchases/lines/download", "GET /api/purchases/order-types",
                            "GET /api/purchases/orders", "GET /api/purchases/orders/download"],          # Order group (Dec 11 J12)
    # stage 6 (web/pages/forecast.js): Yarn forecast (its tabs: the forecast, the data sources, our mills' prices, the
    # backtest report, the settings) and Budget
    "page:forecast": ["GET /api/meta", "GET /api/forecast", "GET /api/forecast/status", "GET /api/forecast/series", "GET /api/forecast/report",
                      "GET /api/forecast/report/download", "GET /api/budget/choices", "POST /api/budget", "GET /api/yarn-data",
                      "GET /api/yarn-data/settings", "GET /api/yarn-data/fetch/{fetch_id}", "GET /api/yarn-data/prices"],
}
# stage 4 (GP, 17 Dec 2026; rules/yarn_sheet_routes.py): Yarn prices' mill sheets, From the web and Suggestions (web/pages/yarn.js);
# Bring in prices > Web sites (web/pages/intake-yarn-data.js, with Data sources)
PAGE_USES["page:prices"] += ["GET /api/yarn-sheets", "GET /api/yarn-sheets/{sheet_id}", "GET /api/yarn-sheets/{sheet_id}/{month}/template", "GET /api/yarn-web", "GET /api/yarn-suggestions"]
PAGE_USES["page:forecast"] += ["GET /api/yarn-web/sites"]

# the AI assistant (the MCP token): a fixed role. Each tool names the address it mirrors (mcp_server.py) and runs only if
# this role holds that address's permission (assistant_refusal). GP, 27 Nov 2026: "if I ask something through the MCP
# connector it should execute everything including the admin role": the Admin role's permissions, kept here in code.
ASSISTANT_ALLOWED = set(DEFAULTS[ADMIN])
ASSISTANT_NOTE = ("The MCP token: one fixed role with the Admin role's permissions. Through it an "
                  "assistant can do what an Admin can: change rates, upload and remove rows, apply drafts, mark alerts seen, "
                  "record and remove negotiation steps, draft messages, and add people and change roles (switching off an admin, or "
                  "taking Admin away, stays with a person, so the admins cannot be locked out; so does bringing in prices from a "
                  "price service, as its key is never given in a chat). Each tool goes through "
                  "the permission of the screen's address it mirrors, and every change is recorded as \"AI assistant\". It is "
                  "not changed here: it is switched on and off by the app setting RIGHTPRICE_MCP_TOKEN.")
MARKS_NOTE = ("Status and Remarks in Right cost are kept on the server (everyone sees the same; changing them needs "
              "\"Record and remove negotiation steps\"). Each person's own marks (saved searches, Library lists) are still kept "
              "in their own browser, as before; they are not shared and not part of these permissions.")
OFF_WORDS = ("Permissions are off: everyone signed in may use everything. They are switched on by the app setting "
             f"{ADMINS_ENV} (the first admins' sign-in addresses).")
NO_ADMIN_WORDS = (f"Note for the admins: the app setting {ADMINS_ENV} names no valid e-mail address, so it gives nobody "
                  "admin rights. Correct it in the Azure portal (web app > Settings > Environment variables).")
UNTRUSTED_WORDS = ("App Service sign-in (Authentication) is off on this web app, so RightPrice cannot trust who is asking and "
                   f"lets nobody in while the app setting {ADMINS_ENV} is set. Turn sign-in back on (web app > Settings > "
                   f"Authentication), or remove {ADMINS_ENV} to open the site to everyone as before.")
NO_SIGN_IN_WORDS = "No Microsoft sign-in reached RightPrice, so it cannot tell who you are. Sign in and try again."
DB_DOWN_WORDS = "Who may use RightPrice is kept in the database, which cannot be read just now. Try again in a minute."
IDENTITY_HEADERS = ("x-ms-client-principal-name", "x-ms-client-principal", "x-ms-client-principal-id", "x-ms-client-principal-idp")
UPN_CLAIMS = ("upn", "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/upn")
_LOCAL = r"[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
EMAIL = re.compile(rf"{_LOCAL}@(?:{_LABEL}\.)+[a-z]{{2,63}}")


# ------------------------------------------------------------------ the setting, and who is asking
def valid_email(text):
    """The address, lower case, if the text is one (as an admin types it); else None."""
    s = str(text or "").strip().lower()
    return s if len(s) <= 254 and EMAIL.fullmatch(s) else None


def setting_entry(text):
    """One address as people write it: "gp@x.com" (quoted), GP <gp@x.com>, mailto:gp@x.com, gp@x.com. (a full stop),
    live.com#gp@outlook.com (how a personal Microsoft account can arrive; the sign-in's value has that dropped too)."""
    s = str(text or "").strip()
    inside = re.search(r"<([^<>]*)>", s)
    if inside:
        s = inside.group(1)
    s = s.strip().strip("\"'`").strip()
    if s.lower().startswith("mailto:"):
        s = s[7:]
    if s.lower().startswith("live.com#"):
        s = s[len("live.com#"):]
    return s.strip().rstrip(".").strip("\"'`").strip()


def _setting_words(part):
    """The entries in one comma-separated part: each <address>, and outside the brackets each word with an @ in it (a
    word without one beside a bracketed address is the person's name). Without brackets, each word is an entry."""
    if "<" not in part:
        return part.split()
    inside = re.findall(r"<[^<>]*>", part)
    rest = re.sub(r"<[^<>]*>|\"[^\"]*\"", " ", part).split()
    return inside + [w for w in rest if "@" in w or "<" in w or ">" in w]


_logged = {}


def admins_setting():
    """None when the setting is not there (permissions off); else (the admins' addresses, entries that are not one).
    A setting with entries but no usable address is said once in the log, without its contents."""
    raw = os.environ.get(ADMINS_ENV)
    if raw is None or not raw.strip():
        return None
    good, bad = [], []
    for part in re.split(r"[,;\n]+", raw):
        if not part.strip():
            continue
        for word in _setting_words(part):
            addr = valid_email(setting_entry(word))
            if addr:
                good.append(addr)
            else:
                bad.append(word.strip())
    good = list(dict.fromkeys(good))
    if _logged.get("raw") != raw:
        _logged["raw"] = raw
        if not good:
            print(f"RightPrice: the app setting {ADMINS_ENV} names no valid e-mail address, so it gives nobody admin rights. "
                  "Correct it in the Azure portal.", file=sys.stderr)
        elif bad:
            print(f"RightPrice: the app setting {ADMINS_ENV} has {len(bad)} {'entry' if len(bad) == 1 else 'entries'} that "
                  "is not an e-mail address, ignored (an admin sees which on Users and roles).", file=sys.stderr)
    return good, bad


def enforced():
    return admins_setting() is not None


def trusted():
    """On Azure the sign-in headers mean something only while App Service sign-in is on: WEBSITE_AUTH_ENABLED, which
    App Service sets (Microsoft, "Environment variables and app settings reference"). Off Azure there is no such setting."""
    if not os.environ.get("WEBSITE_SITE_NAME"):
        return True
    return os.environ.get("WEBSITE_AUTH_ENABLED", "").strip().lower() in ("true", "1")


def duplicated(raw_headers):
    """True when a request carries one of the sign-in headers more than once (raw_headers: (name, value) pairs as sent)."""
    seen = set()
    for name, _ in raw_headers:
        n = (name.decode("latin1") if isinstance(name, bytes) else str(name)).lower()
        if n in IDENTITY_HEADERS:
            if n in seen:
                return True
            seen.add(n)
    return False


def _claims(value):
    """The claims of X-MS-CLIENT-PRINCIPAL (base64 JSON {auth_typ, claims: [{typ, val}], name_typ, role_typ}) as
    [(typ, val)]; [] for anything that does not read as that, so a malformed one counts as absent."""
    if not isinstance(value, str) or not value.strip():
        return []
    text = value.strip()
    try:
        d = json.loads(base64.b64decode(text + "=" * (-len(text) % 4)).decode("utf8"))
    except Exception:
        return []
    claims = d.get("claims") if isinstance(d, dict) else None
    if not isinstance(claims, list):
        return []
    return [(c["typ"], c["val"]) for c in claims
            if isinstance(c, dict) and isinstance(c.get("typ"), str) and isinstance(c.get("val"), str)]


def identity(headers):
    """Who the sign-in says is asking: {signed_in, email, name}. headers: a mapping with lower-case names.
    One value only: X-MS-CLIENT-PRINCIPAL-NAME; when it is absent, the preferred_username claim, then the upn claim.
    Never the display name. "live.com#" in front (a personal Microsoft account) is dropped."""
    claims = _claims(headers.get("x-ms-client-principal"))
    value = (headers.get("x-ms-client-principal-name") or "").strip()
    if not value:
        value = next((v.strip() for t, v in claims if t == "preferred_username" and v.strip()), "") \
            or next((v.strip() for t, v in claims if t in UPN_CLAIMS and v.strip()), "")
    email = value.lower()[:254]
    if email.startswith("live.com#"):
        email = email[len("live.com#"):]
    shown = next((v for t, v in claims if t == "name"), "")         # shown on screen only, never used to identify
    return {"signed_in": bool(email), "email": email, "name": shown.strip()[:120]}


def effective(role, changed):
    """What a role may do: its defaults, with what admins changed (`changed`: {(role, permission): allowed})."""
    if role == ADMIN:
        return set(ALL)
    allowed = set(DEFAULTS.get(role, ()))
    for (r, perm), on in changed.items():
        if r == role and perm in LABEL and perm not in FIXED:
            (allowed.add if on else allowed.discard)(perm)
    for perm, lead in FOLLOWS.items():          # GP's answer 37: no saved choice of its own follows the one it came from
        on = _followed(role, perm, lead, changed)
        if on is not None:
            (allowed.add if on else allowed.discard)(perm)
    return allowed


def _followed(role, perm, lead, changed):
    """The saved choice `perm` follows (FOLLOWS) while it has none of its own: True or False; None when it has its own,
    the one it follows has none, or the role is left out (the Viewer)."""
    if role in FOLLOW_NOT or (role, perm) in changed or (role, lead) not in changed:
        return None
    return changed[(role, lead)]


def _before_database(me, setting):
    """What is decided without the database: None (go on), "admin" (named in the setting), or (status, words)."""
    admins, _ = setting
    hint = "" if admins else " " + NO_ADMIN_WORDS
    if not trusted():
        return 503, UNTRUSTED_WORDS, "setup"
    if not me["signed_in"]:
        return 401, NO_SIGN_IN_WORDS + hint, "sign_in"
    if me["email"] in admins:
        return "admin"
    return None


def person(headers):
    """The person asking and what they may do. let_in False comes with the status and the words of the refusal."""
    return _person_of(identity(headers))


def person_by_email(email):
    """What person() says of the person with this sign-in address, as if they were asking now: the role and permissions
    they hold today (Claude's sign-in, BE-Connect: a connection acts as the person who allowed it, so a role changed or a
    person switched off counts at once). The same rules as a request, App Service sign-in's check included."""
    email = str(email or "").strip().lower()[:254]
    return _person_of({"signed_in": bool(email), "email": email, "name": ""})


# the people let in, as the database holds them, kept PEOPLE_TTL seconds per address (every request of someone not named in
# the setting read the table before 10 Dec 2026): forgotten at once when Users and roles changes anyone (store.after_write)
PEOPLE_TTL = 30
_people, _people_lock, _people_gen = {}, threading.Lock(), [0]


def forget_people():
    """Forget every kept look-up (Users and roles changed someone, or a role's permissions)."""
    with _people_lock:
        _people.clear()
        _people_gen[0] += 1


store.after_write("users", forget_people)


def _looked_up(email):
    """(the person's record found, the roles' changed permissions) for this address, kept PEOPLE_TTL seconds; a failure is
    never kept (raised as it is)."""
    st, now = store.get(), time.monotonic()
    with _people_lock:
        hit = _people.get(email)
        if hit is not None and hit[0] is st and hit[1] > now:
            return hit[2]
        gen = _people_gen[0]
    got = st._read(lambda c: (data_users.find(c, [email]), data_users.overrides(c)))
    with _people_lock:
        if _people_gen[0] == gen:       # not when Users and roles changed someone while this was read
            if len(_people) >= 1000:
                _people.clear()
            _people[email] = (st, now + PEOPLE_TTL, got)
    return got


def names_of(emails):
    """{address: name} for the addresses of the list that have a name (Users and roles), so a page shows who saved something
    by their name, the address in its hover (GP, 13 Dec 2026). Only the names of people already shown by address on that
    page; an address with no name, or not an address (the AI assistant), is left out: the page shows it as it is."""
    want = sorted({str(e).strip().lower() for e in emails or () if e and "@" in str(e)})
    if not want:
        return {}
    try:
        got = store.get()._read(lambda c: data_users.find(c, want))
    except Exception:  # noqa: BLE001 - a name is a nicety: the address stays on screen if the list cannot be read
        return {}
    return {p["email"]: p["name"].strip() for p in got if (p.get("name") or "").strip()}


def add_names(rows, *fields):
    """Each row (a dict; changed in place, and the rows returned) with "<field>_name" beside each of the fields: the name
    (Users and roles) of the address the field holds, "" where it has none (the page then shows the address as it is, and
    not an address, the AI assistant or "<name> via Claude", as it is too). The address itself always stays (its hover:
    RP.kit.byWho). Only the addresses the rows already carry are named, so call it on the rows exactly as this viewer gets
    them: no one is shown who was not already shown (GP, 13 Dec 2026: names, not e-mails, everywhere)."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    names = names_of(r.get(f) for r in rows for f in fields)
    for r in rows:
        for f in fields:
            r[f + "_name"] = names.get(str(r.get(f) or "").strip().lower(), "")
    return rows


def _person_of(me):
    setting = admins_setting()
    out = dict(me, on=setting is not None, role=None, from_setting=False, let_in=False, allowed=[], status=None, why=None,
               why_kind=None)          # sign_in | person (not added, switched off) | database (try again) | setup
    if setting is None:
        return dict(out, let_in=True, allowed=list(ALL), why=OFF_WORDS)
    hint = "" if setting[0] else " " + NO_ADMIN_WORDS
    first = _before_database(me, setting)
    if first == "admin":
        return dict(out, role=ADMIN, from_setting=True, let_in=True, allowed=list(ALL))
    if first is not None:
        return dict(out, status=first[0], why=first[1], why_kind=first[2])
    try:
        found, changed = _looked_up(me["email"])
    except Exception:           # unreachable, busy, or no database named: never let in on a guess
        return dict(out, status=503, why=DB_DOWN_WORDS + hint, why_kind="database")
    if not found:
        return dict(out, status=403, why=f"You have not been given access to RightPrice yet. Ask an admin to add you: you are "
                                         f"signed in as {me['email']}." + hint, why_kind="person")
    rec = found[0]
    out.update(name=rec["name"] or me["name"], role=rec["role"])
    if not rec["active"]:
        return dict(out, status=403, why="Your access to RightPrice has been switched off. Ask an admin if this is a mistake." + hint,
                    why_kind="person")
    if rec["role"] not in ROLES:
        return dict(out, status=403, why=f"Your role ({rec['role']}) is not one RightPrice knows. Ask an admin to set it again.",
                    why_kind="person")
    return dict(out, let_in=True, allowed=sorted(effective(rec["role"], changed), key=ALL.index))


def permission_for(key, path):
    """The permission an address needs: one, or a tuple of pages any of which opens it (None: none assigned)."""
    return ROUTES.get(key) or ROUTES.get(f"* {path}")


def _needs(need):
    return need if isinstance(need, tuple) else (need,)


def opens(need, allowed):
    """Whether a role with these permissions may use an address that needs `need`."""
    return need == MEMBER or any(n in allowed for n in _needs(need))


def check(headers, need):
    """Whether a request may go on to its route: None if so; else (status, words) to refuse it with."""
    if need is None:
        return 403, ("This address has no permission assigned yet, so RightPrice refuses it to everyone until one is "
                     "(rules/access.py, ROUTES).")
    if need == PUBLIC:
        return None
    if need == SHELL:           # the shell carries no data: decided without the database; the page then asks /api/me
        setting = admins_setting()
        first = _before_database(identity(headers), setting) if setting is not None else None
        return first[:2] if isinstance(first, tuple) else None
    p = person(headers)
    if not p["let_in"]:
        return p["status"], p["why"]
    if opens(need, p["allowed"]):
        return None
    return 403, f"Your role ({p['role']}) may not {VERB.get(_needs(need)[0], need)}. Ask an admin if you need to."


# who is using the AI assistant's tools in this request (BE-Connect, Claude's sign-in): the fixed token's role (set by
# server.py's McpGate for /mcp with RIGHTPRICE_MCP_TOKEN, by mcp_server.py for a laptop's stdio, and by the checks for their
# own calls), or a person who allowed Claude, with the role and permissions they hold today (McpGate, for each /mcp
# request). A tool reads it, and runs in a worker thread with it (contextvars follow the thread). Set by nobody: no
# permission at all (NO_CALLER), so a path that forgets to set it is refused, never let in as an admin.
TOKEN_CALLER = {"kind": "token", "name": ASSISTANT, "email": "", "role": ASSISTANT, "allowed": ASSISTANT_ALLOWED}     # the set itself: a change to it counts at once
NO_CALLER = {"kind": "none", "name": ASSISTANT, "email": "", "role": None, "allowed": frozenset()}
_CALLER = contextvars.ContextVar("rightprice_assistant_caller", default=None)
VIA_CLAUDE = "{name} via Claude"            # how a person's changes through Claude are recorded (a question for GP)


def assistant_caller():
    """Who the AI assistant's tools act for in this request: TOKEN_CALLER, a person's (person_caller), or NO_CALLER (nobody
    said: nothing is allowed)."""
    return _CALLER.get() or NO_CALLER


def assistant_as(caller):
    """The AI assistant's tools act for `caller` from here on in this context; give the result to assistant_reset."""
    return _CALLER.set(caller)


def assistant_reset(mark):
    _CALLER.reset(mark)


def person_caller(email):
    """The caller for a person who allowed Claude, as they are today: (caller, None), or (None, why) when they may not use
    RightPrice now (switched off, removed, permissions off, or the database away). Only a person in the list with a role,
    or an admin named in RIGHTPRICE_ADMINS, with permissions on."""
    p = person_by_email(email)
    if not p["on"]:
        return None, OFF_WORDS
    if not p["let_in"] or not p["role"]:
        return None, p["why"] or "This person may not use RightPrice now."
    shown = p["name"] or p["email"]
    return {"kind": "person", "name": VIA_CLAUDE.format(name=shown)[:120], "email": p["email"], "role": p["role"],
            "allowed": frozenset(p["allowed"]), "shown": shown}, None


def assistant_refusal(route):
    """The AI assistant's tools: None if the caller (the fixed token's role, or the person who allowed Claude) may use the
    address the tool mirrors; else the words."""
    need = ROUTES.get(route)
    if need is None:
        return f"This tool mirrors {route}, which has no permission assigned, so it is refused. Nothing was done."
    who = assistant_caller()
    if who["kind"] == "none":
        return "Nobody is named as the caller of the AI assistant's tools in this request, so this is refused. Nothing was done."
    if opens(need, who["allowed"]):
        return None
    if who["kind"] == "person":
        return f"Your role ({who['role']}) may not {VERB.get(_needs(need)[0], need)}, through Claude or on the screens. Nothing was done."
    return f"The AI assistant may not {VERB.get(_needs(need)[0], need)}. Nothing was done."


def me(headers):
    """/api/me: who you are signed in as, your role, and what you may do (the shell hides the rest; the server refuses it)."""
    p = person(headers)
    admin = p["let_in"] and "do:manage_users" in p["allowed"] and p["on"]
    setting = admins_setting()
    return {"permissions_on": p["on"], "signed_in": p["signed_in"], "email": p["email"], "name": p["name"], "role": p["role"],
            "from_setting": p["from_setting"], "let_in": p["let_in"], "allowed": p["allowed"], "why": p["why"],
            "why_kind": p["why_kind"], "sign_in": sign_in_seen(), "setting_ignored": setting[1] if admin and setting else [],
            "marks_note": MARKS_NOTE}


def sign_in_seen():
    """What the app sees of App Service sign-in: "on", "off" (then, with permissions on, nobody is let in), or "not on
    Azure" (a laptop or the checks: nothing to see)."""
    if not os.environ.get("WEBSITE_SITE_NAME"):
        return "not on Azure"
    return "on" if trusted() else "off"


# ------------------------------------------------------------------ the admin page
def _store_for_users():
    return store.get()


def _admin(headers, assistant=False):
    """The admin making a change (their sign-in address, or "AI assistant" for the MCP token's tools), or a refusal:
    changes are made only with permissions on, by an admin. With permissions off anyone signed in could make themselves
    an admin, so nothing is changed then, by a person or by the assistant."""
    if not enforced():
        raise Refused(409, f"Permissions are off, so RightPrice cannot tell an admin from anyone else: changes here are "
                           f"refused until the app setting {ADMINS_ENV} is added (see docs/AZURE_DEPLOY.md, \"Users and roles\").")
    if assistant:
        who = assistant_caller()
        if "do:manage_users" not in who["allowed"]:
            raise Refused(403, f"{'Your role (' + who['role'] + ')' if who['kind'] == 'person' else 'The AI assistant'} may not {VERB['do:manage_users']}.")
        return who["name"]
    p = person(headers)
    if not p["let_in"] or "do:manage_users" not in p["allowed"]:
        raise Refused(403, f"Your role ({p['role'] or 'none'}) may not change who may use RightPrice.")
    return p["email"]


def users_view(headers=None, assistant=False):
    """Everything the admin page shows: the people, each role's permissions (and which differ from the defaults), what
    unticking each page does, the AI assistant's fixed role, and the record of changes. Only with permissions on, and
    only to an admin (or the AI assistant, which holds Admin's permissions): with them off anyone signed in could read
    the people's addresses and the record."""
    if not enforced():
        raise Refused(403, f"Permissions are off, so this page is not shown: anyone signed in could read it. It opens to "
                           f"the admins once the app setting {ADMINS_ENV} is added (docs/AZURE_DEPLOY.md, \"Users and roles\").")
    if assistant:
        who = assistant_caller()
        if "page:users" not in who["allowed"]:
            raise Refused(403, f"{'Your role (' + who['role'] + ')' if who['kind'] == 'person' else 'The AI assistant'} may not {VERB['page:users']}.")
    else:
        p = person(headers or {})
        if not p["let_in"] or "page:users" not in p["allowed"]:
            raise Refused(403, f"Your role ({p['role'] or 'none'}) may not see who may use RightPrice.")
    st = _store_for_users()

    def get(c):
        return data_users.people(c), data_users.overrides(c), data_users.override_rows(c), data_users.audit(c)
    people, changed, rows, log = st._read(get)
    setting = admins_setting()
    grid = {role: {k: {"allowed": k in effective(role, changed), "default": k in DEFAULTS[role]} for k in ALL} for role in ROLES}
    try:                # each tool and the address it mirrors, from the tools themselves (the MCP package may be missing)
        import mcp_server
        tools = dict(mcp_server.MIRRORS)
    except Exception:
        tools = {}
    return {"permissions_on": True, "why_off": None,
            "setting_admins": setting[0] if setting else [], "setting_ignored": setting[1] if setting else [],
            "roles": ROLES, "assistant": {"name": ASSISTANT, "allowed": [k for k in ALL if k in ASSISTANT_ALLOWED], "tools": tools,
                                          "note": ASSISTANT_NOTE},
            "permissions": [{"key": k, "label": label, "fixed": k in FIXED, "group": "Pages" if k.startswith("page:") else "Actions",
                             "unticked": note} for k, label, _, note in PERMISSIONS],
            "grid_note": GRID_NOTE, "grid": grid, "changed": rows, "people": people,
            "admins_in_list": [p["email"] for p in people if p["role"] == ADMIN and p["active"]],
            "audit": log, "marks_note": MARKS_NOTE}


def _clean_name(v):
    name = " ".join(str(v or "").split())
    if len(name) > 120:
        raise Refused(400, "A name of at most 120 characters, please.")
    return name


def _role(v):
    if v not in ROLES:
        raise Refused(400, f"The role must be one of: {', '.join(ROLES)}.")
    return v


def add_person(payload, headers=None, assistant=False):
    who = _admin(headers, assistant)
    st = _store_for_users()
    raw = str(payload.get("email") or "").strip()
    email = valid_email(setting_entry(raw[len("live.com#"):] if raw.lower().startswith("live.com#") else raw))
    if not email:
        raise Refused(400, "Type the person's e-mail address as they sign in to Microsoft, for example name@company.com.")
    name, role = _clean_name(payload.get("name")), _role(payload.get("role"))
    at = store._now()
    with st.tx(write="users") as c:
        if data_users.find(c, [email]):
            raise Refused(400, f"{email} is already in the list: change their role or switch them on there.")
        data_users.add(c, email, name, role, at, who)
        data_users.log(c, at, who, "person added", email, {"name": name, "role": role})
    return {"added": email, "role": role}


def change_person(payload, headers=None, assistant=False):
    """Change a person's role, name, or switch them off or on. The last active admin in the list stays an active admin."""
    who = _admin(headers, assistant)
    st = _store_for_users()
    email = str(payload.get("email") or "").strip().lower()
    at = store._now()
    with st.tx(write="users") as c:
        found = data_users.find(c, [email])
        if not found:
            raise Refused(404, f"{email or 'That address'} is not in the list.")
        old = found[0]
        new = {}
        if "role" in payload and payload["role"] != old["role"]:
            new["role"] = _role(payload["role"])
        if "name" in payload and _clean_name(payload["name"]) != old["name"]:
            new["name"] = _clean_name(payload["name"])
        if "active" in payload and bool(payload["active"]) != old["active"]:
            new["active"] = bool(payload["active"])
        if not new:
            raise Refused(400, "Nothing to change: that is how it is already.")
        stays_admin = new.get("role", old["role"]) == ADMIN and new.get("active", old["active"])
        if old["role"] == ADMIN and old["active"] and not stays_admin and data_users.active_admins(c) == [email]:
            raise Refused(400, f"{email} is the last admin in the list, so they stay an admin. Make someone else Admin first.")
        if assistant and old["role"] == ADMIN and old["active"] and not stays_admin:
            # two calls (add someone as Admin, switch the other off) would otherwise lock the admins out
            raise Refused(403, f"The AI assistant does not switch off an admin or take Admin away from them: a person does that on "
                               f"Users and roles. {email} stays an admin. Nothing was changed.")
        data_users.update(c, email, at, who, **new)
        if "role" in new:
            data_users.log(c, at, who, "role changed", email, {"from": old["role"], "to": new["role"]})
        if "name" in new:
            data_users.log(c, at, who, "name changed", email, {"from": old["name"], "to": new["name"]})
        if "active" in new:
            data_users.log(c, at, who, "switched on" if new["active"] else "switched off", email, {})
        if new.get("active") is False:
            from rules import connector      # BE-Connect: switched off withdraws their Claude connections for good
            connector.withdraw_person(c, email, by=who)
            from rules import notify         # BE-Notifications: switched off turns their devices' 7 AM yarn prices off
            notify.remove_person(c, email)
    return {"changed": email, "what": sorted(new)}


def set_permissions(payload, headers=None, assistant=False):
    """Give a role a permission, or take one away: payload {"changes": [{"role", "permission", "allowed"}]}. Admin always
    has everything, and user admin stays Admin's alone."""
    who = _admin(headers, assistant)
    st = _store_for_users()
    changes = payload.get("changes")
    if not isinstance(changes, list) or not changes:
        raise Refused(400, "No change was sent.")
    for ch in changes:
        if not isinstance(ch, dict) or ch.get("role") not in ROLES or ch.get("permission") not in LABEL or not isinstance(ch.get("allowed"), bool):
            raise Refused(400, "Each change needs a role, a permission RightPrice knows, and allowed true or false.")
        if ch["role"] == ADMIN:
            raise Refused(400, "Admin always has every permission: it cannot be changed.")
        if ch["permission"] in FIXED:
            raise Refused(400, f"\"{LABEL[ch['permission']]}\" stays with Admin alone.")
    at, done = store._now(), []
    with st.tx(write="users") as c:
        changed = data_users.overrides(c)
        for ch in changes:
            role, perm, on = ch["role"], ch["permission"], ch["allowed"]
            if (perm in effective(role, changed)) == on:
                continue
            # a permission that follows another (FOLLOWS, GP's answer 37) stays as it is when the one it follows changes:
            # it is written down first, as it stands
            for follower, lead in FOLLOWS.items():
                if lead == perm and (role, follower) not in changed and role not in FOLLOW_NOT:
                    now = follower in effective(role, changed)
                    after = dict(changed); after[(role, perm)] = on
                    if (follower in effective(role, after)) != now:
                        data_users.set_override(c, role, follower, now, at, who)
                        changed[(role, follower)] = now
            # no row of its own when the choice is what the role would have without one (its default, or for a permission
            # that follows another, what that one gives)
            without = {k: v for k, v in changed.items() if k != (role, perm)}
            base = perm in effective(role, without)
            data_users.set_override(c, role, perm, None if on == base else on, at, who)
            if on == base:
                changed.pop((role, perm), None)
            else:
                changed[(role, perm)] = on
            data_users.log(c, at, who, "permission given" if on else "permission taken away", role,
                           {"permission": perm, "label": LABEL[perm], "verb": VERB[perm], "default": perm in DEFAULTS[role]})
            done.append({"role": role, "permission": perm, "allowed": on})
        # a row written down for a permission that follows another goes again once it says only what the role would
        # have without it (so a role put back to its defaults shows no change)
        for key in [k for k in changed if k[1] in FOLLOWS]:
            without = {k: v for k, v in changed.items() if k != key}
            if changed[key] == (key[1] in effective(key[0], without)):
                data_users.set_override(c, key[0], key[1], None, at, who)
                changed.pop(key)
    return {"changed": done}
