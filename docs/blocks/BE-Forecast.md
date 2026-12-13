# BE-Forecast: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-forecast). The yarn forecast (public price sources read and reviewed, models trained in the background, twelve months ahead) and the Budget view.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/forecast: the run's `asked_by_name`; GET /api/yarn-data/settings: each change's `by_name` (rules/access.py add_names). The e-mails stay. Checked: check_server for this block.

## Quote rows per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

The budget view's `_fabrics` and `budget_choices` read only the quote lines the person sees (purchases are everyone's).
## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: a yarn with no price yet is left out of today's computed yarn prices and the forecast (`rules/yarn_data.py`, `rules/forecast.py`); its rate goes out as null.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Repo clean-up, PR 69 review (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`rules/forecast.py`: the cotton forecasts' semi-combed spinner is a yarn setting (`cotton_spinner`), kept as it is in
use before any reading is kept (`pin_cotton_spinner`, in `yarn_data.keep`), so a new market load never moves the cotton
forecasts by itself; until set, the data's pick (the same on a server whose data has not changed). When the data would
pick another spinner the forecast page says so; only an admin changes it (Yarn forecast > Settings, `cotton_spinner` in
POST /api/yarn-data/settings, a spinner the data holds). Checked: check_server part layer (made_up_data_checks).

## Repo clean-up, follow-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

Checked that a deploy changes nothing: on a database that holds loaded market prices, the forecast page and a
spinner series, the semi-combed spinner, the yarn-data sources' held counts, today's rates, the dated rates page and
table answer the same with the made-up market file in the code as with no file at all, and nothing is refused (409).
Checked: check_server part layer (made_up_data_checks).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `rules/forecast.py`: the semi-combed cotton reference is the spinner with the most counts in the market history
(alphabetical on a tie), not a named spinner. `rules/yarn_data.py`: the market_file source refuses the made-up market file
(409) unless RIGHTPRICE_MADE_UP_DATA=allow. Live reads the market file only on an admin's load, so the forecast and yarn data
keep answering from the database after a deploy; a new load needs the real file in /home/rightprice-data/inputs/. Checked: check_server part layer (made_up_data_checks), forecast part.

## Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)

GP's decision (29 Nov 2026): stage 6 is **yarn price prediction with real machine learning, a year ahead, for budgeting**,
and fabric costs worked out from the predicted yarn prices and the mill cost inputs. **Built so; the rate master is never
changed**; the forecast shows only on Prices > Yarn forecast and Prices > Budget (and the assistant's stage 6 tools); since
GP's answer S6-2 today's should-cost follows a fibre's scope where it holds a price in rupees a kilo (below).
- **Data** (`yarn_sources.py`, `rules/yarn_data.py`, `data_yarn.py`, `db/008_yarn_forecast.sql`; 006 and 007 are stage
  2b's): monthly from 2010 where it exists, each figure kept with its source and the reading it came from. Sources: World
  Bank Pink Sheet (Cotton A Index, Brent, Jan 2010 to Oct 2026), the WPI item indices (11 items, Apr 2012 to Oct 2026,
  the 2011-12 base linked into the 2022-23 base by each item's own average ratio over the 37 months both cover; the
  blended yarns and PSF from Apr 2023 only), the Textile Commissioner's note (19 series of cone and hosiery combed cotton
  yarn, Coimbatore 20s to 80s, Ahmedabad, Amritsar, Jan 2021 to Jun 2025) and lint workbook (5 varieties, Oct 2018 to Mar
  2025), CAI's spot rates (Shankar-6 = Gujarat ICS-105 29 mm, three days a month averaged, Oct 2021 to Nov 2026), the
  market file in hand (45 series; 29 with 24 months or more) and the rate master's Shankar-6 history (Jan 2022 to Jun
  2026). **CAI and the Textile Commissioner are off until GP turns them on** (Settings says why: CAI's terms allow
  personal, non-commercial use only; the Textile Commissioner asks for permission and a credit). Each source is read on
  the server (an admin action, `do:yarn_data`; or through the assistant) from the web or from the copy saved with the code
  (`inputs/public_sources/`, taken 29 Nov 2026), into a review table, and kept only when a person keeps it; keeping
  replaces that source's figure for each month it gives (the old one kept, marked replaced) and starts a training.
- **Hosts from this build machine:** thedocs.worldbank.org, txcindia.gov.in and caionline.in answered (through the
  session's proxy; the app's own fetch, which connects straight to the checked address, is refused here by the
  machine's network, so the checks read the saved copies). **eaindustry.nic.in sends its certificate without its
  issuer's** (Let's Encrypt YR1): curl worked once the issuer was added from the address the certificate names, so the
  app's fetch now completes such a chain the same way (`price_import._issuer_bundle`; checked on the saved certificate,
  not end to end from the app here). The app setting `RIGHTPRICE_CA_BUNDLE` can name a company proxy's bundle.
- **The prediction** (`forecast.py`, `forecast_job.py`, `rules/forecast.py`): naive ("price stays as today"), seasonal
  naive, ARIMA(2,1,0) on the log price (least squares) and gradient boosting (scikit-learn, one model across all series,
  on own changes over 1/3/6/12 months and the drivers a month late: Cotton A Index, Brent, Shankar-6, the fibre's WPI),
  backtested on rolling monthly origins from Jan 2014 (153 origins; each origin sees only what was known then), MAPE over
  the 12 months ahead, the gain's 95% interval by a moving-block bootstrap. **GP's rule** (2 points better, interval above
  zero, 12 origins at least) decides per series; otherwise "price stays as today", said with why. Each forecast has a 95%
  interval from the backtest's errors at that horizon. Training runs as a separate process (never holding pages), on
  demand, when data is kept, when a setting changes; each training is stored with when, why, data through which month,
  and its metrics. `requirements.txt` adds scikit-learn and xlrd (no GPU; about 70 s to 3 min a training).
- **Result on the data in hand: no model passes GP's rule for any series** (29 series with the default sources; 52 with
  CAI and the Textile Commissioner on). Every forecast is "price stays as today". The gradient boosting comes closest
  on raw cotton (MCX spot +0.5 points, 95% −1.1 to +1.9) and loses on most; the seasonal naive loses everywhere by 1 to
  9 points; the ARIMA is within a point of the baseline. Baseline MAPE a year ahead: WPI items 3 to 9%, polyester
  filament 7.5 to 10%, MU Spin A cotton 9 to 10%, Shankar-6 about 5.5%, the Textile Commissioner's yarn 7 to 17%.
- **Where the forecast takes a yarn price** (Settings on the Yarn forecast page, per fibre; fibres can be added):
  1 RightPrice's combined dataset, 2 a price site's data, 3 our mills' prices. Defaults cotton 1, every other fibre 3.
  Each yarn rests on one series (its "reference": the closest by count and kind among the scope's series that are on,
  have 24 months or more, and run to within 6 months of the newest); its rate ahead is today's rate times that series'
  movement, so today's cost stays today's should-cost. Cotton counts rest on MU Spin A semi-combed (to 50s) or the cotton yarn
  WPI; polyester, viscose, linen and poly cotton (scope 3) stay as today until our mills' prices hold 24 months. A price
  site's key is never kept (typed on Bring in prices for one call; refused in Settings and in the assistant's tool).
- **Screens** (`web/pages/forecast.js`, `forecast.css`; the side panel untouched, the pages are tabs of Prices): Yarn
  forecast (each yarn: today, 6 and 12 months ahead, the model or "price stays as today" and why, what it rests on and
  through which month, the chart with the interval band, the backtest against the baseline, the 12 months; tabs Data
  sources, Our mills' prices, Backtest report (and as Excel), Settings); Budget (Right cost codes, a Fab group or
  fabric-list rows: previous month, today, a month ahead, % change, how much is yarn, and with the latest mill cost
  sheets' inputs, their drafts without yarn applied in memory; every figure names its yarn prices). Bring in prices
  gains "Add as a price site's data". Permissions: `page:forecast`, `do:yarn_data` (Admin and Rates editor); our mills'
  prices need `do:edit_rates`. 17 assistant tools.
- **GP's answers (29 Nov, later):** S6-1 movement only (as built); **S6-2 today's should-cost follows the scope** (built:
  `masters.TODAY_YARN`, set by `rules/common.py` to `rules/yarn_data.today_rates`; a scope holding a price in rupees a kilo
  gives today's yarn rate, else the rate master's; every cache of today's costings keys on `common.rates_key()`, the rate
  master's version and a fingerprint of those prices; with the defaults nothing changes, checked row by row); S6-3 CAI and
  the Textile Commissioner kept, off (GP switches them on for his own learning); S6-4 both a monthly market file and
  mills' prices. Recorded in docs/QUESTIONS_FOR_GP.md.
- **Cold review of 78c816f (29 Nov), fixed with a check each:** a mills' price of any past month became today's rate
  (now only a month not earlier than the rate master's rate date; history never moves today's cost); GST-only months
  were used (now the rate master stands; the forecast's history prefers prices without GST too); the list's yarn
  what-if and a yarn draft were overridden by the scope (now the what-if moves today's rate, scoped or not, and a copy
  with its own figure keeps it); a fetched issuing certificate was trusted as a root (now used only if it is a CA's, in
  date, signed the site's certificate and is signed by a trusted root, and the temporary file is deleted: so
  eaindustry.nic.in, whose issuer YR1 hangs from ISRG Root YR, which certifi does not hold yet, is refused and the WPI is
  read from its saved copy); a label in the chart's markup and tooltip is escaped, and the Excel report writes text, never
  formulas; a keep is one transaction (a failed keep leaves the reading for review) and writes in batches; readings and
  the training's watcher run on connections of their own (store.own_connection); the budget tool's description.
- **Left as they are:** the budget's "previous" month uses a dated rate of that month where there is one, else today's
  rate moved back by the yarn's series; a yarn resting on the market file (data through Jun 2026) reaches only Jun
  2027; scope 2's API fetch goes through Bring in prices (its address is noted in Settings, not pre-filled there); the
  market file and the rate master's cotton are read again only when someone presses Read.
