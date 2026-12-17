# Putting RightPrice on Azure

The portal's menu names change from time to time; the settings below are what matter.

## Live site (set up 24 Nov 2026)

`https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net`: web app `rightprice`,
resource group `rightprice-rg`, plan `ASP-rightpricerg-a720` (Basic B1, India South Central),
Azure for Students subscription. Every push to `main` redeploys it through
`.github/workflows/main_rightprice.yml`.

The start command runs `server.py`, which serves the whole app: one front end (the shell, with every
page in it) and the API. The Startup Command is `bash startup.sh`.

Since stage 4 (27 Nov 2026) the earlier Streamlit screens (`/classic`) are retired, and with them the app
setting `RIGHTPRICE_UI`. If it is still set on the web app it does nothing; it can be deleted (Web app >
**Settings** > **Environment variables**). Web sockets are no longer needed and can be turned off. To go back,
revert the merge of stage 4 in GitHub: the deploy brings the earlier screens back.

Lessons from the first setup:

- A student subscription allows only a few regions (Policy > Assignments > Allowed resource
  deployment regions). "South India" was refused; "India South Central" was allowed.
- Connect GitHub and let the first deploy finish **before** setting the startup command. With the
  command set and no code, the app fails to start, the site shows 503 and Deployment Center cannot save.
- The Free F1 plan ran out of its daily processor quota ("Site Disabled", status "Quota exceeded").
  Basic B1 is the smallest plan that runs the tool comfortably.
- Stopping the web app does not stop the B1 charge; scale the plan down to Free F1 to stop paying.

## Before you start

- An Azure subscription (Azure for Students, a free trial, or pay-as-you-go).
- The private GitHub repository `rightprice`.
- The deploy copies the whole repository to the server. Besides `data/Rate_Master.xlsx` (a fresh database's first rate
  master), the running app reads `pilot/` (Right cost's pilot fabrics, Pilot results), `inputs/` (the purchase file that
  came with the code, the market yarn history, the public sources' saved copies) and `data/plm_specs_for_po.csv` (until
  the Fab library holds a list): docs/INPUT_FILES.md says which file is read for what.

## 1. Create the web app

Portal > **App Services** > **Create** > **Web App**.

| Field | Value |
|---|---|
| Name | `rightprice` (gives `https://rightprice.azurewebsites.net`; add letters if the name is taken) |
| Publish | Code |
| Runtime stack | Python 3.11 |
| Operating system | Linux |
| Region | Central India, or the nearest one your subscription allows |
| Pricing plan | Basic B1 for daily use. Free F1 works for a trial but sleeps and has a daily limit |

## 2. Connect GitHub

In the web app > **Deployment Center**: Source **GitHub**, sign in, pick the `rightprice`
repository and the `main` branch, then Save. Azure adds a workflow file to the repository, and every
push to `main` updates the site. Run `git pull` on your laptop afterwards to receive that file.

## 3. Settings

Web app > **Settings** > **Environment variables** > App settings. Add:

| Name | Value | Why |
|---|---|---|
| `DATABASE_URL` | `postgresql://rpadmin:YOUR-PASSWORD@rightprice-db.postgres.database.azure.com:5432/postgres?sslmode=require` | The PostgreSQL database that keeps everything (see "The database" below). Without it every page says "RightPrice needs a PostgreSQL database: set DATABASE_URL (see README)" |
| `RIGHTPRICE_DATA` | `/home/rightprice-data` | Imported price files are kept here and survive redeploys and restarts; a new install's first start copies the data files found here into an empty database. It also holds `push-key.bin`, the key the 7 AM yarn prices' VAPID key is sealed with (made by the app, never in the database, the code or a log): if it is lost, the app makes a new pair and each device turns on again when next opened |
| `RIGHTPRICE_DB_POOL` | optional; not set: `4` (1 to 20) | How many database connections the pages share (10 Dec 2026). Four suits App Service B1 (one core) with the Burstable B1ms database (50 connections, about 35 for the app): with at most a dozen background connections that is 16 at most, and 32 for a moment while a deploy starts the new copy beside the old one. Connections are closed when idle (the pages' after 1 minute, keeping one; a background job's after 5 minutes), so the usual count is far lower. Raise it only with a bigger plan for both |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `false` (since 4 Dec 2026; `true` before) | Who installs the packages in `requirements.txt`: `false`, GitHub (the faster deploy); `true`, Azure, on every deploy. See "How a deploy works" below |

Web app > **Settings** > **Configuration** > General settings:

| Setting | Value |
|---|---|
| Startup Command | `bash startup.sh` |
| Web sockets | Either (nothing in the app needs them since 27 Nov 2026) |
| Always on | On (not available on the Free plan). The 7 AM yarn prices need it (IA v3 part I, 9 Dec 2026): their timer runs inside the app every 5 minutes, and an app that Azure puts to sleep sends nothing |

Save, then restart the app. The first start takes a few minutes.

## 4. Limit who can open it

Web app > **Settings** > **Authentication** > Add identity provider > **Microsoft**.
Set "Restrict access" to **Require authentication**. Without this, anyone with the address can open the tool.

## How the rate master behaves on the server

- The rate master is kept in the database, every saved version of it (`rate_version`). The one in use is the latest.
- A push that changes `data/Rate_Master.xlsx` in GitHub does **not** replace the database's rate master; that file is
  only where an empty database begins (and what the offline scripts read and change on a laptop).
- New rate tables are the exception. When a new version of the code needs tables the database's rate master does not
  have (the mill rate card, 24 Nov 2026), the app adds them the first time it opens it, as a new version: the one before
  is kept as it was. Rates edited on the server are kept, the printing rate included.
- To take a copy of the live rate master, use the downloads on the Rate tables screen, or `python store.py export <new
  folder>` in the SSH window (below).

## The database

RightPrice keeps all its data in PostgreSQL: the rate master (every version), the fabric list, the negotiation tracker,
the alerts marked seen, the mill cost sheets, status and remarks, the app's settings, users and roles, dated yarn rates,
the purchase history and Fab groups, the Fab library and the yarn forecast. **It is the only store since 1 Dec 2026**
(GP's decision): the files store and the SQLite store are gone. Yarn price documents brought in through the price intake
stay as files in `/home/rightprice-data/price_sources`.

The database: Azure Database for PostgreSQL flexible server `rightprice-db`
(`rightprice-db.postgres.database.azure.com`, port 5432, SSL required), administrator `rpadmin`, resource group
`rightprice-rg`, India South Central, PostgreSQL 16, Burstable B1ms, 32 GiB, backups 7 days, public access with
"allow Azure services" on. Created by GP; the deployment completed on 27 Nov 2026. The app uses the default database,
`postgres`. **The live site moved to it on 27 Nov 2026 at 12:13 UTC**, when the files in `/home/rightprice-data` were
copied in and checked; it has run on it since. Its firewall: "Allow public access from any Azure service within Azure to
this server" ticked (without it the app timed out); a tighter choice is one firewall rule per outbound address of the
web app (web app > Networking). Never add "0.0.0.0 - 255.255.255.255".

### What dropping the files store changed on the live site (1 Dec 2026)

Nothing in the database. No table is changed, dropped or emptied, and no new table file comes with the change. At each
start the app adds any table files not yet applied (none new) and, finding the database holding the data, copies nothing.
The files in `/home/rightprice-data` (as they were at the move, with `moved_to_database.json` beside them) are left as
they are; the app no longer reads them. Removing `DATABASE_URL` no longer goes back to them: the app then shows "RightPrice
needs a PostgreSQL database" on every page. `python store.py keep-database` is no longer needed (the files no longer
stop a start); it says so and does nothing.

### A new install

1. Create the database (as above) and add the app setting `DATABASE_URL`:

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | `postgresql://rpadmin:YOUR-PASSWORD@rightprice-db.postgres.database.azure.com:5432/postgres?sslmode=require` |

   Type the password exactly as it is, even with `@ # : / ? %` in it, and do not percent-encode it (write `@`, not
   `%40`): the app reads the setting itself. Apply, and confirm the restart. The password stays in Azure; never paste it
   into a chat.
2. At its first start on the empty database the app adds its tables and copies in the data files it finds in
   `RIGHTPRICE_DATA` (`Rate_Master.xlsx` and any dated copies beside it, `costing_log.csv`, `negotiations.json`,
   `alerts_seen.json`, `cost_sheets.json`, `item_status.json`, `app_settings.json`: what `python store.py export`
   writes), in one transaction, checked: every file reads back exactly as from the file, every fabric on the list costs
   the same to the paisa; anything different and nothing is kept. With none of them it begins from the rate master that
   came with the code. The files are only read; `moved_to_database.json` is left beside them, and with it there an empty
   database (a wrong database name in the setting) is refused instead of being filled again from old files.
3. Open `/api/store?raw=1` (signed in): `"store": "postgres"`, `"ok": true`, and under `copied_in` > `checked` >
   `summary` what came in. `counts` gives how many of each it holds.

If something is wrong, `/api/store` says what and what to do. The pages answer "503" with the reason meanwhile.
- **"could not be reached"** (a timeout): the app tries again by itself every 15 seconds. Check that `rightprice-db` is
  running (it can be stopped in the portal) and, under its own **Networking** (not the web app's), that "Allow public
  access from any Azure service within Azure to this server" is ticked and saved. This was the cause on 27 Nov. A wrong
  password says "password authentication failed". Do not remove `DATABASE_URL` for an outage: without it nothing works.
- **"Copying the files in was stopped and nothing was kept"**: nothing moved and the database was left empty; send the
  message to the build session.

### A copy of the data as files

`python store.py export /home/rightprice-data-export-YYYYMMDD` in the SSH window (web app > Development Tools > SSH, in
`/home/site/wwwroot`) writes what the database holds, in the data files' own form, into a new folder (it changes nothing
else): the rate master in use, the fabric list, the tracker, alerts seen, mill cost sheets, status and remarks and the
app's settings. The purchase history, users, dated rates, the Fab library and the forecast are in the database's own
backups (7 days, Azure portal) only.

**Not tried by the build session** (it has no Azure access): `python store.py ...` in the web app's SSH window. That
window may not have the app's packages or settings loaded; if a command says a module is missing or that `DATABASE_URL`
is not set, stop and ask the build session rather than trying other things. Everything else above was tried on a test
PostgreSQL 16 in the build container.

### Cost

The portal showed USD 22.08 a month for this server, with "Free up to 750 hours" and "Free up to 32 GB" (the free
services of the first 12 months). Check Cost analysis for `rightprice-db` after the first week. (The SQLite fallback
agreed earlier is gone with the files store, GP 1 Dec 2026: PostgreSQL is the only store.)

## Users and roles (stage 3 of the rebuild)

Microsoft sign-in decides who can reach the site; RightPrice's own list decides what each person may do there. Until
the app setting `RIGHTPRICE_ADMINS` is added, the app behaves as before: everyone who can sign in may use everything
(the page Users and roles, under the user icon, says "Permissions are off"). Deploying the code changes nothing for
anyone.

With the setting on:
- nobody gets in until an admin adds them on Users and roles (their e-mail address, name and role). Someone signed in
  but not added sees: "You have not been given access yet. Ask an admin to add you: you are signed in as <their
  address>". Everything with data they ask the server for is refused (403); the page itself (which holds no data) opens
  without the database, so a slow database never stops the site from opening;
- the addresses in the setting are always Admin, whether or not they are in the list;
- the server checks every request against the person's role; the screens only hide what the role may not use;
- every change on Users and roles (a person added, a role changed, someone switched off or on, a permission given or
  taken away) is kept in the record at the foot of that page, with who made it and when;
- `/mcp` (the AI assistant) is not affected: it still needs its token, and nothing else.

The four roles, as GP decided on 27 Nov 2026 (the pages and actions of each can be changed on Users and roles):

| Role | May |
|---|---|
| Admin | Everything, users included |
| Rates editor | Every page; uploads, tracker steps, alerts seen, drafts, Purchases' uploads and Fab group merges; no rate edits and no applying mill cost sheet drafts (an Admin's alone, GP 17 Dec 2026); no user admin |
| Buyer | Every page; uploads, tracker steps, alerts seen, drafts; no rate edits; no user admin |
| Viewer | Every page, to read; changes nothing |

Every page is in the shell (since stage 4), and each page offers only the buttons the person's role may use (the server
refuses the rest whatever a page shows). Each person's own marks (Status and Remarks in Right cost, saved searches, Library lists) stay in
their own browser, as before.

What a tick does, plainly:
- **Actions** (edit rates, apply drafts, upload, record steps, mark alerts seen, draft messages, manage users) are
  strict: a role without one cannot do it anywhere, whatever a screen shows.
- **Pages** decide which pages a role can open. They are **not** a way to keep figures secret. Data several pages read
  stays open to a role that has any of them, so unticking one page never breaks another (the Dashboard reads the fabric
  list and the quote alerts; Compare reads the fabric list; Right cost's fabric pages cost the fabric). Many figures
  show on more than one page: the Dashboard shows the pilot results by fabric type and by supplier, the cotton price by
  year and the mill rate card's terms; the drop-down lists every screen loads carry the yarn master with its rates, for
  anyone let in. The admin page says, for each page, what unticking it hides and where its figures still show.
- The screens shown inside the shell from the earlier front end (the Dashboard, the price pages, Bulk upload, Create
  cost, Compare, the pack, Mill cost sheets) still show their buttons to a role that may not use them; pressing one
  answers "Your role (...) may not ...". Stage 4 moves these screens into the shell and can hide them then.

How the person is read: from `X-MS-CLIENT-PRINCIPAL-NAME` alone, as App Service's sign-in sets it, or, only when that is
absent, from the sign-in's `preferred_username` or `upn` claim; never from the display name. Microsoft describes that
header as "a human-readable name ... such as an email address or user principal name" and does not say which it is for
a personal or a guest account, so add each person by the address the refusal shows them (a personal account written
`live.com#name@example.com` is read as `name@example.com`). A request carrying a sign-in header twice is refused.

App Service sign-in must stay on. On Azure the app trusts the sign-in headers only while App Service says sign-in is on
(the setting `WEBSITE_AUTH_ENABLED`, which App Service sets itself). If Authentication is ever turned off while
`RIGHTPRICE_ADMINS` is set, nobody is let in, admins included, and the page says why: turn sign-in back on, or remove
`RIGHTPRICE_ADMINS`.

### Switching it on

Do this only with the database in use (`/api/store` says `"store": "postgres"` and `"ok": true`): the list of people
is kept in the database. With the setting on and no database, only the addresses in the setting can use the site, and
everyone else is told a database is needed.

Going back is always one step: deleting the app setting `RIGHTPRICE_ADMINS` (and restarting) returns the site to how it
is today, open to everyone who can sign in. The list of people and the record are kept for later.

1. Before adding anything, open `https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/api/me`
   (signed in) and check two things:
   - `"email"` is your own address, as you sign in. That exact address goes into the setting.
   - `"sign_in"` says `"on"`. It is how the app reads App Service's own setting `WEBSITE_AUTH_ENABLED`, which the
     build session could not see on the live site. If it says `"off"` while Authentication is on in the portal, do not
     add `RIGHTPRICE_ADMINS`: with it, nobody would be let in. Tell the build session what `/api/me` shows.
2. Web app `rightprice` > **Settings** > **Environment variables** > **App settings** > **+ Add**:

   | Name | Value |
   |---|---|
   | `RIGHTPRICE_ADMINS` | that address, for example `gp@yourcompany.com` (more than one: separate them with commas) |

   Apply, and confirm the restart. The app also reads `"gp@yourcompany.com"`, `GP <gp@yourcompany.com>`,
   `mailto:gp@yourcompany.com`, `live.com#gp@outlook.com` and a full stop after the address. Anything that is still not an e-mail address is
   ignored (an admin sees which on Users and roles). If the setting names no valid address at all, nobody is an admin
   from it: everyone refused is told "the app setting RIGHTPRICE_ADMINS names no valid e-mail address", and the Log
   stream says so too.
3. After a minute, open the site, then the user icon > **Users and roles**. It should say "Permissions are on" and show
   your address as always Admin. (If instead you are shut out, delete `RIGHTPRICE_ADMINS` again: the site is as before.) Add yourself as Admin in the list too, so you stay an admin if the setting is changed
   later. From now on, the others see "You have not been given access yet" until you add them, so add them straight
   away (next steps).

### Adding the 10 people

1. Each person must be able to sign in to the site with Microsoft. The sign-in was set up with the express settings
   ("Workforce configuration (current tenant)", supported account type "Current tenant - Single tenant"), which lets in
   the accounts of your own Microsoft Entra directory and its guests. Someone from outside it is invited as a guest:
   [Microsoft Entra admin center](https://entra.microsoft.com) > **Entra ID** > **Users** > **Invite external user**:
   their e-mail address and name, tick **Send invite message**, **Review and invite**, **Invite**. They open the
   e-mail "Microsoft Invitations on behalf of ..." and press **Accept invitation**. Inviting needs at least the
   "Guest Inviter" or "User Administrator" role in that directory. If the directory belongs to a college (an Azure for
   Students subscription can sit in one), you may not have that role: ask the build session for the other way (a
   directory of your own).
2. On Users and roles > **Add a person**: their e-mail address (as they sign in), name and role, then **Add**.
3. Ask each to open the site. If one sees "You have not been given access yet", the page shows the address Microsoft
   gave for them: add exactly that address (a guest account can arrive under another address than the one invited).

Changing a role, switching someone off or on, and changing what a role may do are on the same page. Nobody is ever
deleted, only switched off, so the record keeps its meaning. The last Admin in the list cannot be made something else or
switched off: make someone else Admin first.

### Switching it off

Delete the app setting `RIGHTPRICE_ADMINS` and restart: everyone who can sign in may use everything again. The list of
people and the record are kept for when it is added back. While it is off, the Users and roles page is not shown and
nothing on it can be changed (the app cannot tell an admin from anyone else then, and the page lists people's addresses).

The app setting `RIGHTPRICE_UI` (which once ran the earlier screens alone, without these checks) is retired with them
(stage 4): it does nothing now, and can be deleted.

**Not tried by the build session** (it has no Azure access and cannot sign in): everything above on the live site.
What was tried: the app, on a test PostgreSQL 16 and on SQLite, given the headers Microsoft documents for a signed-in
person ("Work with user identities in AuthN/AuthZ", updated November 2026: `X-MS-CLIENT-PRINCIPAL-NAME`, and
`X-MS-CLIENT-PRINCIPAL` holding the claims, which "external requests aren't allowed to set"). Which address Microsoft
puts there for a guest or a personal Microsoft account was not seen, nor the value App Service gives
`WEBSITE_AUTH_ENABLED` on this web app (Microsoft's reference says only that it is "injected ... to indicate whether App
Service authentication is enabled"; the app takes `True` or `1` as on). If switching permissions on shows everyone
"App Service sign-in (Authentication) is off" although it is on, remove `RIGHTPRICE_ADMINS` (the site opens as before)
and tell the build session. Optional, also not tried: in the
Entra admin center, the app's Enterprise application > Properties > "Assignment required?" = Yes, then Users and
groups > add the 10, so that nobody else can even sign in.

## Letting an AI assistant in (MCP), and e-mail drafts

Two app settings, both optional. Web app > **Settings** > **Environment variables** > App settings:

| Name | Value | Why |
|---|---|---|
| `ANTHROPIC_API_KEY` | your Claude API key | "Draft a message to the mill" is written by Claude. Without it a fixed template is used and the dialog says so |
| `RIGHTPRICE_MCP_TOKEN` | a long random secret, 24 characters or more | Switches on `/mcp`, the way in for an AI assistant. Without it `/mcp` answers 404 |

Restart the app after adding either.

**The token is an admin key (GP's decision, 27 Nov 2026).** Whoever holds it can do, through an assistant, everything an
Admin can do in the app: change rates, upload and remove fabrics, apply mill cost sheet drafts, mark alerts seen, record
and remove negotiation steps, and add people and change their roles. Keep it as you keep the Azure password: only in the
app setting and in your own Claude Desktop settings, never in an e-mail, a chat or a file you share.

**Stay named in `RIGHTPRICE_ADMINS`.** The assistant does not switch off an admin or take Admin away from one (a person
does that on Users and roles; GP kept this on 28 Nov 2026), so it cannot lock the admins out; but keep your own
address in the app setting all the same: an admin named there is always let in as Admin, whatever happens to the list
of people.

### The MCP endpoint and Microsoft sign-in

The site requires Microsoft sign-in for every address, and an AI assistant cannot sign in. So `/mcp` has to be let
through the sign-in, and is then protected by the token alone: every request must carry
`Authorization: Bearer <the token>`. Nothing else is let through.

1. Make the token. In Cloud Shell (the `>_` icon at the top of the portal) run `openssl rand -hex 32` and keep the
   result somewhere safe. Treat it like a password: anyone holding it can do what an Admin can.
2. Add it as the app setting `RIGHTPRICE_MCP_TOKEN` (table above) and restart.
3. Let `/mcp` through the sign-in. The portal's Authentication page has no box for this; Microsoft's setting is
   `globalValidation.excludedPaths` in the app's authentication settings (documented under "authsettingsV2").
   In Cloud Shell:

   ```
   az extension add --name authV2
   az webapp auth show --resource-group rightprice-rg --name rightprice > auth-before.json
   az webapp auth update --resource-group rightprice-rg --name rightprice --excluded-paths "[/mcp, /mcp/health]"
   az webapp auth show --resource-group rightprice-rg --name rightprice --query "properties.globalValidation"
   ```

   The last command should show `excludedPaths` holding `/mcp` and `/mcp/health`, with `requireAuthentication`
   still `true`. **Not tried by the build session** (it has no Azure access): Microsoft's page lists
   `--excluded-paths` but gives no example of how the list is written. If the command complains about the value,
   try `--excluded-paths "/mcp,/mcp/health"`, or set the two paths in Resource Explorer
   (`resources.azure.com` > the web app > `config` > `authsettingsV2` > `globalValidation.excludedPaths`).
   `auth-before.json` is the settings as they were, to put back if anything looks wrong.
4. Check it from any computer (replace the token):

   ```
   curl -i https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/mcp/health
   curl -s -H "Authorization: Bearer THE-TOKEN" https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/mcp/health
   ```

   The first must answer `401` with "A token is needed" (a redirect to login.microsoftonline.com means step 3 has
   not taken; `404` "switched off" means step 2 has not). The second must answer `{"ok": true, ...}`, with
   `"tools": 45`. Then open the site's home page in a private window: it must still ask for Microsoft sign-in.

### Cutting it off

- **At once, for everyone:** delete the app setting `RIGHTPRICE_MCP_TOKEN` (web app > Settings > Environment
  variables) and restart the app. `/mcp` then answers 404 to everything; nothing else on the site changes. This one
  switch also turns off Claude's own sign-in (below): its addresses answer 404 and no connection works until the
  setting is back. **Deleting the setting pauses Claude's access; putting it back resumes it:** every connection
  still in force (not withdrawn, not past its 180 days) works again as it was. To end a connection for good, withdraw
  it on **Claude connections**, or switch the person off on Users and roles.
- **If the token may have been seen by someone else:** make a new one (step 1), put it in the app setting in place
  of the old one, and restart. The old token stops working at once; put the new one in your Claude Desktop settings.
- **To see what the assistant changed:** on the database (the live site), every change it makes is recorded as "AI
  assistant": on Users and roles (Record of changes) for people and roles; in a fabric's Log for tracker steps; in
  the rate master's versions (`/api/store` shows who saved the one in use) for rates; on the fabric list, Mill cost
  sheets and the dated yarn rates for what was added or removed. There is one token, so the record cannot say which
  person was behind the assistant. A person connected through Claude's own sign-in (below) is recorded as
  "<their name> via Claude" instead. Not recorded by name, on the screens either: who removed mill cost sheet rows (they
  are deleted), and who brought in a PDF or picture kept as a price source (it is named by its time).
- The assistant is not on the admin page's list of people and its column there cannot be unticked: it is a fixed
  role in the code, and the token is the switch. `RIGHTPRICE_ADMINS` does not affect it (it needs its token, and
  only its token).

### Connecting Claude on the web, phone and desktop (Claude's own sign-in)

Since 8 Dec 2026 (BE-Connect) RightPrice has its own sign-in for Claude, as MailHub does. Each person connects Claude
as themselves, and Claude then has only that person's role: a Buyer's Claude cannot change rates. Changes are recorded
as "<their name> via Claude". It needs Users and roles on (`RIGHTPRICE_ADMINS`) and the MCP token setting (above), which
stays the one switch for all of Claude's access. No new Azure app is needed.

**One Azure setting, once (GP; done 8 Dec 2026):** let Claude reach the sign-in's public addresses without the
Microsoft screen. These answer only what Claude needs to sign in (no data, no person); the "Allow Claude?" page itself
stays behind Microsoft sign-in. `az webapp auth update --excluded-paths` does not work in Cloud Shell's az version
(8 Dec 2026: "unrecognized arguments"), so read the settings, add the paths, and write them back. In Cloud Shell, one
line at a time:

```
URL="https://management.azure.com/subscriptions/$(az account show --query id -o tsv)/resourceGroups/rightprice-rg/providers/Microsoft.Web/sites/rightprice/config/authsettingsV2?api-version=2022-03-01"
az rest --method get --url "$URL" > auth-now.json
jq '.properties.globalValidation' auth-now.json
jq '.properties.globalValidation.excludedPaths = ["/mcp","/mcp/health","/.well-known/oauth-protected-resource","/.well-known/oauth-protected-resource/mcp","/.well-known/oauth-authorization-server","/oauth/token","/oauth/revoke"]' auth-now.json > auth-new.json
az rest --method put --url "$URL" --body @auth-new.json --query properties.globalValidation
```

The last line must list those seven paths, with `requireAuthentication` still `true`. `auth-now.json` is the settings
as they were, to put back (`--body @auth-now.json`) if anything looks wrong. Do not add `/oauth/authorize` or
`/oauth/consent`: they must stay behind Microsoft sign-in.

Check it (replace the address with the site's):

```
curl -s https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/.well-known/oauth-authorization-server
curl -i https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/mcp
```

The first must answer a short JSON with `"issuer"` (a redirect to login.microsoftonline.com means the paths have not
taken). The second must answer `401` with a `WWW-Authenticate` line naming `resource_metadata`.

**Each person, once:**

1. In Claude (claude.ai, the phone app or Claude Desktop): **Settings** > **Connectors** > **Add custom connector**.
   Name: RightPrice. Address: the site's address followed by `/mcp`. Leave the advanced settings empty. Click **Add**,
   then **Connect**.
2. RightPrice's "Allow Claude?" page opens (after the Microsoft sign-in, if asked). It shows who you are, the app and
   what your role may do. Click **Allow**. Claude says it is connected; the tools show in a new chat.
   If Microsoft's sign-in ends on an HTTP 401 page instead, open the site itself in the same browser, sign in there,
   then click **Connect** in Claude again (8 Dec 2026).
3. To withdraw it: RightPrice > the user icon > **Claude connections** > **Withdraw**. An admin sees everyone's there.
   Removing the connector in Claude withdraws it too.

A connection lasts up to 180 days; Claude renews its access by itself until then. Someone given another role on Users
and roles has that role at Claude's next request. Someone switched off there has every Claude connection withdrawn for
good: switched on again, they allow Claude again (the old connections do not come back). The site address Claude is given is
`https://<WEBSITE_HOSTNAME>`; set the app setting `RIGHTPRICE_PUBLIC_URL` only if the site is reached at another
address (a custom domain).

**Optional settings** (each has a default; set one only if Anthropic changes its addresses):
`RIGHTPRICE_CLAUDE_CLIENT_HOSTS` (default `claude.ai,claude.com`: whose client documents are accepted) and
`RIGHTPRICE_CLAUDE_REDIRECTS` (default `https://claude.ai/api/mcp/auth_callback`: where the page may send you back;
Claude Code's own `http://localhost/callback` is always allowed).

### Connecting Claude Desktop

Claude Desktop's own "custom connector" screen does not send a fixed token, so use the `mcp-remote` bridge, which
runs on your computer and adds the token to every request. It needs Node.js (nodejs.org, the LTS installer).

1. In Claude Desktop: **Settings** > **Developer** > **Edit Config**. This opens `claude_desktop_config.json`.
2. Put this in it (or add the `"rightprice"` part to the `"mcpServers"` already there), with your token after
   `Bearer `:

   ```
   {"mcpServers": {"rightprice": {
       "command": "npx",
       "args": ["-y", "mcp-remote",
                "https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net/mcp",
                "--header", "Authorization:${AUTH_HEADER}"],
       "env": {"AUTH_HEADER": "Bearer THE-TOKEN"}}}}
   ```

   The token sits in `"env"`, not in the header line itself: on Windows, Claude Desktop breaks a value with a space
   in it (`Bearer THE-TOKEN`) when it starts `npx`, and `mcp-remote` puts `${AUTH_HEADER}` back together.
3. Quit Claude Desktop fully (also from the tray icon) and open it again. RightPrice's tools show under the tools
   icon in a new chat. Ask "What is the store status of RightPrice?" to try it.
4. Claude Desktop asks before each tool that changes something (they are marked as such), and before each tool that
   makes RightPrice's server fetch a web address (Bring in prices from a web page) or sends fabric figures
   to Anthropic (a draft to a mill, when the Claude key is set); read what it says before you allow it. The assistant
   is told to change a rate only when you ask for that change, and to say the old and the new figure first.

Tried by the build session on 27 Nov 2026 against the app on its own machine (not the live site): `mcp-remote` 0.1.37
and 0.17.1 with exactly these arguments, listing the tools (40 then; 46 with stage 5's dated rates; 45 since 28 Nov, without the price service), reading a rate table and adding a cotton price (saved as
"AI assistant"). Claude Desktop itself was not tried.

- **On a laptop, on that laptop's own data** (no token, no Azure): `{"mcpServers": {"rightprice": {"command":
  "python", "args": ["C:\\path\\to\\rightprice\\mcp_server.py"]}}}`. The same tools; with no sign-in there,
  changes to people and roles are refused (they need the database and `RIGHTPRICE_ADMINS`).
- **A build session checking a deploy**: with the token saved for the site's host through the secure form, it can
  call `/mcp/health`, which reports which code is running. Remember the token is an admin key.

### What the assistant can do (45 tools)

Each tool does what one address of the screens does, through the same rule, with the same refusals:

- **Read:** cost a fabric; find costings; a fabric's brief and negotiation steps; a supplier's page and the list of
  suppliers; a negotiation pack; the quote alerts; the fabric list (with a yarn price move tried); the rate tables,
  the yarn master, cotton prices; the dated yarn rates and what loading the market history would give; the Dashboard's
  panels and what negotiation has won; the pilot results; mill cost sheets and their drafts; Users and roles with the
  record of changes; where the data is kept (`store_status`); cost a filled template (nothing kept).
- **Change (Claude Desktop asks first):** edit a rate table (cell by cell, giving the figure the table holds now and
  the new one; or the whole table, only with the stamp of the table it read, every column given; a figure moved to
  more than twice or under half what it was needs your explicit yes; no rate below zero, or of zero where a rate is
  always paid, on the screen too; the version before is kept); add a cotton price (a date still to come is refused, on
  the screen too; a price past twice or under half the newest needs your explicit yes); Bring in prices (read a file or
  a public web page, never this machine, a private network or the cloud's own addresses; map its columns; add the
  checked rows to the market reference or as dated yarn rates); enter
  or remove a dated yarn rate, load the market history's dated rates; upload a mill's sheet or a template to the
  fabric list, add one fabric, remove rows; upload and remove mill cost sheets, and apply their drafts on the figures
  you were told (a draft that moved since is refused, on the screen too; one that moves a rate past twice or under half
  needs your explicit yes); mark alerts seen or bring them back; record a
  tracker step (two at the same moment: one is kept), undo its own, or remove any step; add a person, change a role or
  name, switch someone on, change what a role may do. The last admin in the list stays an admin.
- **Not through the assistant (GP, 28 Nov 2026):** switching off an admin or taking Admin away (a person does that on
  Users and roles, so the admins cannot be locked out); and bringing in prices from a price service, because that
  needs the service's key and a key is never pasted in a chat: do it on the screen (Market prices > Yarn prices > Bring in prices > A price
  service), which uses the key for that one call and does not keep it. The screen keeps the same guards (public
  addresses only, never a sign-in, cookie or host header).
- **Draft a message to a mill** (nothing is sent to the mill or kept; with the Claude key set, the figures go to
  Anthropic's API to write it, so Claude Desktop asks first).

A file (a mill's sheet, a price list) is given to a tool as base64 with its name. **Not tried:** whether Claude
Desktop can hand a file you attach to a tool that way (it may see only the file's text). If it cannot, upload the file
on the screen. Downloads (the template, the list as Excel, cost sheets) stay on the screens.

When a later stage adds an action to the app, it adds the matching tool (mcp_server.py, "Adding a tool"); the checks
fail until it does.

## How a deploy works

Every push to `main` (and Actions > "Build and deploy Python app to Azure Web App - rightprice" > Run workflow) runs
`.github/workflows/main_rightprice.yml`, one job:

1. GitHub writes this commit's id into the file `BUILD`, then installs `requirements.txt` into a virtual environment
   `antenv/`, inside the App Service's own Python 3.11 image (`mcr.microsoft.com/appsvc/python:3.11_...`, the
   `BUILD_IMAGE` in the workflow), so the packages fit the web app's Python and Linux exactly. If the image cannot be
   pulled or pip fails (ResolutionTooDeep, a package gone), the run stops here, red, and the site keeps running the code
   it has. Since 10 Dec 2026 the built `antenv.tar.gz` is kept in GitHub's cache, keyed on `requirements.txt`'s hash, the
   `BUILD_IMAGE` tag and the month: a deploy that changes neither (most of them) takes it from there and skips the install
   (about 1.5 minutes); a changed `requirements.txt`, a new image or a new month builds afresh (the month: packages
   `requirements.txt` does not pin are taken again at least monthly). The app's own files are compiled every run.
2. The packages are compiled (`.pyc`) and packed into one archive, `antenv.tar.gz` (about 245 MB). The zip holds the app,
   `BUILD` and that archive: about 250 MB but only about 400 files. The app is started from the zip in the same image
   with `bash startup.sh` and no database; `/mcp/health` must answer, naming this build in its header. If it does not, the
   run stops, red, nothing deployed.
3. The app setting `SCM_DO_BUILD_DURING_DEPLOYMENT` decides how it goes to Azure:
   - **`false`** (or not set): the zip is deployed with "clean" (what was in `/home/site/wwwroot` is removed first,
     including Azure's earlier build output, which would otherwise still start the old code). Azure installs nothing; it
     unpacks the zip and restarts. At the start `startup.sh` unpacks `antenv.tar.gz` once to the machine's own disk
     (`/tmp/rightprice-antenv-<build>`, as Azure unpacks its own build to `/tmp`), not run from the slow network share
     `/home/site/wwwroot`, and puts its packages first on `PYTHONPATH`. A restart of the same build finds it unpacked.
     Unpacking took 4 s on the build machine; on the web app, reading the 245 MB from the share first, expect some tens of
     seconds (the Log stream says how long: "antenv.tar.gz unpacked to ... in N s").
   - **`true`**: as before 4 Dec 2026: the code without `antenv.tar.gz`, and Azure (Oryx) runs pip on every deploy (5 to
     10 minutes; on 3 Dec it gave up with ResolutionTooDeep and the old code stayed live).
   - It cannot be read: nothing is deployed, the run is red (it is not known who would install the packages).
   With `false`, the web app's stack must be `PYTHON|3.11` (Configuration > General settings), the Python `antenv` is
   built for; otherwise the run stops before deploying.
4. Every answer of the app carries the header `X-RightPrice-Build` with the id in `BUILD` (a laptop has no `BUILD` and
   sends none). After the deploy the site must answer `/mcp/health` from the app with this commit's id (its token-free
   401 "A token is needed" is enough) three times in a row, within about 10 minutes. The old instance answers with the
   old id, so it cannot pass. A 503, a sign-in redirect or no answer turns the run red: look at the web app's Log stream.

**Switching to the faster deploy (GP, once).** Either:
- GitHub: Actions > "Build and deploy Python app to Azure Web App - rightprice" > **Run workflow** > "Who installs the
  packages": **no: GitHub builds them (fast)** > Run. The run sets the app setting to `false` and deploys. This uses the
  deploy's own Azure sign-in (set up by Deployment Center); if Azure refuses it, the run fails at "Who installs the
  packages" before deploying, and the portal is the way:
- Portal: web app `rightprice` > **Settings** > **Environment variables** > App settings > `SCM_DO_BUILD_DURING_DEPLOYMENT`
  > Value `false` > Apply > Apply > Confirm (the app restarts on the code it has). The next push to `main`, or a run by
  hand with "as set", deploys the fast way.

Until then every deploy goes as before (now with the build check of step 4 as well). Expected times (the earlier deploy:
about 8 minutes, of which Azure's build about 6.5): GitHub's part about 2.5 minutes (image, pip, compiling, the archive,
the start check), then the upload of about 250 MB and Azure's unpacking of about 400 files (not yet measured; expected
well under the earlier build), then the new instance's start with its unpacking, until `/mcp/health` names the new
build. The first run will tell: its "Deploy to Azure Web App" step shows the upload and unpacking, and the last step how
long the new build took to answer.

**Going back to Azure's build:** run the workflow by hand with **yes: Azure builds them**, or set the app setting to `true`
in the portal and push. **Before reverting this workflow** to the earlier one, set it to `true` first: the earlier workflow
ships the code without packages and needs Azure's build.

## If the page does not load

- Web app > **Log stream** shows the start-up messages.
- "Application Error" straight after deploy usually means the packages are still installing, or the
  startup command is missing. The Log stream's first lines from `startup.sh` say where the packages came from
  ("antenv.tar.gz unpacked to ... in N s", "packages from ...") or that they are missing.
- A page that stays on "Loading..." or says "This page could not be loaded": open the browser's
  console (F12) for the reason, and check the Log stream for errors from the server.

## Cost

The plan is charged by the hour whether or not anyone uses the app. Check the current B1 price in the
Azure pricing calculator, and stop or delete the web app and its App Service plan when it is not needed.
