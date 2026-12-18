# FE-Messages: history

What changed in this block and why, newest first. The block itself (its files, requests, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-messages). Person-to-person messages (`web/pages/messages.js`, `web/pages/messages.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Joined with the server (18 Dec 2026, branch claude/project-thread-7sym7x; not merged)

The screens run on the real BE-Messages server (no stand-in): field names, the line key "Fabric list|<id>", refusals ({error} and
the access layer's {detail}) and India times all agreed. A paste keeps the heading and up to 200 rows under it ("200 of 229 rows");
New message's @ list opens right under the words, above a pasted table (it covered the counter and Send). check_browser's
messages section now walks the real app: a Buyer's table to the Admin, Apply to Yarn prices saving six prices in one version, a
line's @ list and the server's refusal, a reply, the Admin's Delete forever; the rates are put back after.

Checked: check_browser messages; blocks_check; pictures at 1366x800 and 390x844 from the real app.

## The screens (18 Dec 2026, branch msg-screens; GP's approved plan of 18 Dec 2026; not merged)

- `window.RP_MESSAGES = {mountInbox, compose, lineBox, unread}` against the messages contract (BE-Messages, built in parallel):
  the inbox list, New message with Excel cells pasted as a table and the @ picker, the Apply to Yarn prices pop-up (a bottom
  sheet on a phone), and the fabric page's "Messages on this line" card (FE-Fabric-Page's Item tab, beside the inputs on a
  computer, below on a phone). The bell's wiring is FE-Notifications', later.

Checked: blocks_check; check_browser messages (the server faked in the browser); pictures at 1366x800 and 390x844.
