# FE-Connections: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-connections). Claude connections (`#connections`, `web/pages/connections.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Works as: the person's name (the server's email_name), the e-mail in its hover (RP.kit.byWho), the e-mail where there is no name; the Withdraw question names the person by name. The page's own names map, always empty, is gone. Checked: check_browser connector (updated: the name shows, the e-mail is in the hover and not on screen). Look only on the pages: no figure, rate or costing rule changed.

## Cold review fixes, track 5 (13 Dec 2026, branch look13-track5-admin; not merged)

Fix from the cold review: Withdraw always asks first; where the app's own confirm box is missing it asks with the browser's own confirm (it went ahead without asking). Checked: check_browser connector.

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

Claude connections: each list (Yours; an admin's Everyone else's) on the one table (RP.table with the rows held in the browser), each row still .cn-item; Withdraw a Web Awesome button (.cn-out); Works as stays the e-mail, as before (names would need /api/connections to send them: a question for GP, since the page is open to anyone let in and /api/users needs page:users); how to connect behind the ⓘ; Last used stays a column even when no connection was used yet (it says "never"). connections.css cut to the phone's card.

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the full lead (and the admin sentence) behind the ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Claude as a custom connector (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

New block. GP's plan: RightPrice gets its own Claude sign-in, like MailHub; a person adds RightPrice in Claude > Settings >
Connectors, clicks Connect, allows it on RightPrice's "Allow Claude?" page (behind the site's Microsoft sign-in), and
Claude then works as that person with their role, on web, phone and desktop; withdrawn at any time on Claude connections.
The fixed key (RIGHTPRICE_MCP_TOKEN) and Claude Desktop work as before, and that setting stays the one switch for all of
Claude's access. Checked: check_server connector part (checks/connector_checks.py), check_browser connector section.
