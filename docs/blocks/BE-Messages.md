# BE-Messages: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-messages). Messages between the people on Users and roles (`db/220_messages.sql`, `data_messages.py`, `rules/messages.py`, `rules/messages_routes.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Joined with the screens (18 Dec 2026, branch claude/project-thread-7sym7x; not merged)

Run with FE-Messages on the real app (made-up people of each role): the admins the app setting names are recipients too (a
Buyer's yarn table could not reach an Admin who is not also added on the list); a table's rows[0] is its heading, so the limit is
the heading and 200 rows under it, and the push says "Table: N rows" with N the rows under the heading (agreed with the screens);
check_server's "Setting off" list allows Delete forever of a message to be refused while roles are off, as /api/delete-forever is;
the Admin page's Delete forever text names messages.

Checked: ruff; check_server part messages; check_server part access; check_browser messages (now on this server); blocks_check.

## Messages between people (18 Dec 2026, branch msg-server; GP's approved plan of 18 Dec 2026; not merged)

New block. Send to people named, to everyone (Admin), or on a Right cost line (only people who already see the line may be named); limits 2,000 letters, 200 rows x 15 columns, 200 letters a cell; read marks and the unread count; replies; Web Push to recipients' devices with the words cut to 180 letters and "Table: N rows"; a yarn table's preview (by Yarn or a Similar name) and Apply to Yarn prices (Admin, through `yarn_prices.save_rows`, the upload's own rule, one save, noted "From <sender>'s message"); Admin's Delete forever (also kind "message" of `/api/delete-forever`; a line's messages and a person's deliveries go with them). `rules/yarn_prices.py`'s upload build became `_taking`, shared with `save_rows` (no rule changed). `store.LOCKS_WITH` has "messages" (no lock, no version).

Checked: ruff; check_server part messages (`checks/messages_checks.py`, "Messages:"), with yarnlist (the upload's own checks); blocks_check.
