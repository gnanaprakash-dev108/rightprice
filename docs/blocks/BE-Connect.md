# BE-Connect: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-connect). Claude's own sign-in to RightPrice (`rules/connector.py`, `rules/connector_routes.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/connections: each connection's `email_name` (the person's name in Users and roles) beside its e-mail (kept), only for the connections the person already sees (theirs; an admin everyone's). Checked: check_server connector; checks/connector_browser.py now proves the name, the e-mail in its hover, and that Bea's answer holds only her own.

## Claude sign-in: the cold review's fixes (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

GP kept everything as built (one switch; "<name> via Claude"; 180 days / 30 days sliding; the page in the account menu;
tools filtered by role; no MailHub "armed" step). Fixed after the review: a person switched off on Users and roles has
every connection withdrawn for good (`withdraw_person`, in the same users transaction; switched on again, they allow
Claude again); deleting RIGHTPRICE_MCP_TOKEN stays a pause (put back, the connections in force work again, as
AZURE_DEPLOY.md now says); the client-document fetch has one deadline for the whole fetch (CIMD_DEADLINE, 8 s; at most
CIMD_AT_ONCE fetches at a time), not only a socket timeout. Checked: check_server connector, access and assistant parts.

## Claude as a custom connector (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

New block. GP's plan: RightPrice gets its own Claude sign-in, like MailHub; a person adds RightPrice in Claude > Settings >
Connectors, clicks Connect, allows it on RightPrice's "Allow Claude?" page (behind the site's Microsoft sign-in), and
Claude then works as that person with their role, on web, phone and desktop; withdrawn at any time on Claude connections.
The fixed key (RIGHTPRICE_MCP_TOKEN) and Claude Desktop work as before, and that setting stays the one switch for all of
Claude's access. Checked: check_server connector part (checks/connector_checks.py), check_browser connector section.
