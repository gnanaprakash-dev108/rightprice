# FE-Market-Dashboard: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-dashboard). Market prices > Dashboard (`#market`, `web/pages/market.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- New page, Market prices' first tab: four tiles (USD, EUR, Shankar-6, the person's first 7 AM yarn else the first priced yarn) with price, today's % and a sparkline; the chips Yarn · Cotton · Exchange rate; the watchlist beside the picked price (big price, change over the chosen range, the chart with 1W to All, range low and high, the year's low and high, the cheapest mill where Our mills' prices has one).
- A phone: the four in one card, the chips, a list (Groww's); a row opens its own view (`#market/<id>`) with the chart and the mills' prices. The bottom bar's Prices opens this page.
- Every figure is GET /api/market's (rules/market.py), the same as the bell's Market today and the 7 AM message.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.
