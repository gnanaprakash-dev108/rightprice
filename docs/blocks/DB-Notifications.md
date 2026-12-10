# DB-Notifications: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-notifications). The notifications' tables (`db/110_notifications.sql`, `data_notify.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Yarn prices at 7 AM (9 Dec 2026, branch claude/peaceful-gates-22pf80-t7-alert; IA v3 part I; not merged)

New block, new tables only (migration 110): notify_key (the VAPID pair, the private half sealed with a key kept in
RIGHTPRICE_DATA, never here), notify_device, notify_choice, notify_claim (one row per device and morning: the first copy
of the app to write it sends, so a deploy's two copies never send twice), notify_morning (the figures a person's last
morning message carried, for the (+2)). Checked: check_server part notifications.
