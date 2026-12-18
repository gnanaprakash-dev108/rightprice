# BE-Notifications: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-notifications). Notifications by Web Push inside the app (`rules/webpush.py`, `rules/notify.py`, `rules/notify_routes.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The 1:31 PM rate and big yarn moves (18 Dec 2026, branch rate-push; GP's plan "Messages, @mentions and the 1:31 PM rate", sections 1 and 2b; not merged)

`rules/notify.py`: "Exchange rate today" (`fx_run`, on every wake after the fetch): once FBIL's own USD and EUR rate of today is in (never ECB's backup; a weekend or holiday has none), "USD Rs 90.46 (+0.11) · EUR Rs 105.97 (−0.08) · FBIL 18 Dec" to every device turned on, claimed "fx-alert-<date>-<device>", until 6 PM (then dropped); off with fx_daily's "1:31 PM notification" switch. "Yarn prices changed" (`yarn_moved`, from rules/yarn_prices.py): up to 3 yarns, biggest move first, claimed "yarn-move-<rate version>-<device>" (once a save). Both through `_broadcast`; the push service's answers are handled by one rule for all three messages (`_settle`: 429/5xx/not sent freed, 404/410 device removed, no answer kept, other refusals kept and logged). Checked: check_server parts notifications and fx_daily on a made-up clock and a fake push service.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- The 7 AM figures are rules/market.py's (the Dashboard's): yarn vs last month, cotton vs the previous reading; the quiet line and the order still follow the change since the previous morning. The timer also reads the cotton sites (rules/cotton_sites.tick).

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

The 7 AM message is now "Market today": its first line USD and EUR, the last FBIL rate with its change % against the working day before (rules/fx_daily.py; left out when an Admin switches "7 AM notification: USD and EUR" off); its second Shankar-6, then the chosen yarns (a yarn that moved first), each with its change % against the previous morning message (was in rupees, after the yarns), then any other currency picked. The window, the claims and the devices as before. The same timer calls fx_daily.tick() first. Checked: check_server parts notifications (checks/notify_checks.py, its words updated) and fx_daily.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`rules/notify.py` uses the clock's IST (its own made-up clock kept). The notification's short "24 Jun" form is unchanged. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Yarn prices at 7 AM: the cold review's fixes (9 Dec 2026, same branch; not merged)

The addresses' rules run in worker threads (never on the event loop); a morning's message is worked out before its claim,
a claim left unsent for 10 minutes is freed, a message the server cannot make is kept as refused and logged once; the
key file is made with an exclusive create where the data folder refuses links (Azure's /home); a port that is not a number
is a 400; another person's device is never taken over (409); a subscription made again takes over that morning's claim.
cryptography pinned at the version the CI lock already had (50.0.2), the lock otherwise unchanged. Checked: part
notifications (26 checks).

## Yarn prices at 7 AM, the server side (9 Dec 2026, branch claude/peaceful-gates-22pf80-t7-alert; IA v3 part I, GP's answers Q50-Q52; not merged)

New block. GP's spec (docs/specs/ia-v3.md, part I): every day at 7:00 India time one notification on each device that
turned it on, "Yarn prices today", like MailHub's morning summary, by Web Push with no paid service. Built: RFC 8291
encryption and RFC 8292 VAPID with `cryptography` (proved on RFC 8291's Appendix A example); the VAPID pair made on first
use, its private half sealed with a key in RIGHTPRICE_DATA (a lost key gives a new pair; the sheet sees the key change);
a timer in the app every 5 minutes, sending from 7:00 to 10:00 once per device and day (claim "yarn-alert-<date>-<device>"
in the database); 429/5xx or a network error before sending frees the claim, a timeout after sending keeps it, 404/410
removes the device, other refusals are kept and logged. The message: the yarn master's rates (Q51), the latest Shankar-6
price and currency rate, a bracket against the person's previous morning message (Q50), "No new yarn prices since <date>",
old cotton/currency figures dated. Anyone with page:prices turns it on per device and picks figures (Q52); Log out and a
person switched off turn devices off. The Notifications sheet (FE-Notifications) comes after the shell (track 1).
Checked: check_server part notifications (checks/notify_checks.py) on a made-up clock and a fake push service.
