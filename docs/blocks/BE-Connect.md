# BE-Connect: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-connect). Claude's own sign-in to RightPrice (`rules/connector.py`, `rules/connector_routes.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Claude as a custom connector (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

New block. GP's plan: RightPrice gets its own Claude sign-in, like MailHub; a person adds RightPrice in Claude > Settings >
Connectors, clicks Connect, allows it on RightPrice's "Allow Claude?" page (behind the site's Microsoft sign-in), and
Claude then works as that person with their role, on web, phone and desktop; withdrawn at any time on Claude connections.
The fixed key (RIGHTPRICE_MCP_TOKEN) and Claude Desktop work as before, and that setting stays the one switch for all of
Claude's access. Checked: check_server connector part (checks/connector_checks.py), check_browser connector section.
