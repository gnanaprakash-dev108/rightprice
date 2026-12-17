# FE-Notifications: history

What changed in this block and why, newest first. The block itself (its files, requests, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-notifications). The Notifications sheet the bell opens (`web/pages/notify.js`, `web/pages/notify.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- The bell's panel opens with "Market today": USD, EUR, Shankar-6 and one yarn, each with its price, % and sparkline (GET /api/market?view=today); a row opens it on the Dashboard.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

Type only: 11.5 px raised to 12 px.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The Notifications sheet (9 Dec 2026, branch claude/peaceful-gates-22pf80-t7-screen; IA v3 part I4, I5; not merged)

New block. GP's spec (docs/specs/ia-v3.md, part I): the bell (bottom of the side panel; on a phone, the account sheet)
opens Notifications: "Yarn prices at 7 AM" with Turn on (asks the browser's permission on this device), Send a test (one
of three: the push service refused it, took it, this device showed it; one per 10 seconds), Turn off, and which yarns
(Cotton 30S, 40S, 60S, Shankar-6 and USD at first; each person may change them). An iPhone in a Safari tab is told only
the home-screen app (iOS 16.4+) can get it, with the Add to Home Screen steps. Built: the sheet as `window.RP_NOTIFY`
(a card beside the folded panel on a computer, the shared bottom sheet on a phone); the message's preview; the person's
devices with Turn off; the bell only for a role with page:prices (Q52; the foot item's `need`, FE-Shell). The shell asks
the service worker for its "push-check" when the app opens (`web/offline.js`). Checked: check_browser section notify
(a fake Push API in the page, a fake push service in the server, no network).
