# Handover for the next build session

Written 4 December 2026, 06:30 UTC, at the end of a long session (`main` at 3d8c4e8). Read this file first, then
[PROGRESS.md](../PROGRESS.md) (what is live, GP's open decisions, the nine rules) and [BLOCKS.md](BLOCKS.md).

## Who and what

- **GP** owns RightPrice and is a fabric buyer. He uses it to know the fair ex-mill price (Rs/m) of woven fabric and to
  negotiate with mills.
- **How he wants to work:**
  - Act as a senior engineer: a strong foundation and no rework.
  - Ask his decisions as select-an-option questions.
  - Keep his desktop side panel as it is. Phone behaviour, menu entries and the phone bottom bar may change.
  - Report in plain words.
- **Security he has asked for:**
  - Never paste secrets in chat.
  - Never commit his purchase, PLM or quote data or real mill names; checks use made-up data (`checks/fixtures/made_up.py`).
  - On the live site use read-only assistant tools unless he asks.
  - Never change the seed database `rp_seed`. Copy it with `CREATE DATABASE x TEMPLATE rp_seed` and drop the copy after.

## State: everything built is merged and live

Merged PRs 57 to 63 on 3-4 Dec 2026: F0, pins, Blends, Home money, F2, P2, F2.5. PROGRESS.md has the details. No branch
holds unmerged work. Live is checked: deep health OK, 23 migrations, 128 tools, no new errors.

Sign-in on 4 Dec (PROGRESS.md, "Sign-in"): permissions are on and GP can sign in. GP was choosing between guest
invites (setup A, so colleagues can use their GP's company work e-mails) and any-Microsoft-account (setup B, where those
work e-mails need their IT's admin consent). Ask GP which is in place before advising on sign-in.

## Next work, in GP's order (ask him to confirm)

1. **F3: one table tool everywhere.**
   - One table component on every list page: sort, filter, column picker, export, phone cards.
   - The pages are Right cost, the desk, Mills, Purchases lines, Fab library, Fab groups, Suppliers, Uploads and Meeting
     sheets.
   - Then a whole-app cold review on desktop and phone (the `elephant-goldfish` skill, rule 7).
2. **Repository clean-up, then the history rewrite.** See PROGRESS.md, open decision 5. Do it last, after F3 merges, and
   show GP the file list first. The tree is clean on branch claude/bold-goldberg-0v4g5t (4 Dec 2026): made-up names and
   made-up data files (`tools/make_up_masters.py`). Deploying it needs no manual step: live reads the market file
   (`inputs/Yarn_Inteliigence_Master.xlsx`) only when an admin asks (Prices > Yarn prices "See what it holds" / Load, the
   yarn data source "market_file", or their assistant tools), never at startup or for a forecast or yarn-data page; those
   read the database, which already holds the loaded prices. The code's copy is made up and refused as data (409), so only
   a new load needs GP's real file in `/home/rightprice-data/inputs/` (found at each load: no restart). The cotton
   forecasts' spinner is kept as a yarn setting and changed only by an admin. The spinner the dated rates surely match is data:
   the one supplier of the dated market rates the database holds, else the one linen spinner of the file itself
   (`rules/dated.sure_spinner`), never a name in the code. The live rates are safe: the code's rate master
   is written only into a database with no rate version (`store.begin_rates`).
3. **Small follow-ups:**
   - The purchase-year upload reader needs its own zip guard, ratio only (a year's file can open up past 60 MB).
   - The rate master is still brought up to date, and a version saved, on the first read after a code upgrade
     (`masters._add_missing_tables` via `up_to_date`). Move that to startup so no GET ever saves.
   - Optional: a runbook. GP deferred it.

## How this session worked (keep doing it)

**Tracks.** Each piece of work is a track:
- a builder agent in its own worktree, on branch `claude/sleepy-dirac-dknzrp-<track>` from `origin/main`;
- then a fresh cold reviewer who reads only the diff;
- fixes go back to the same builder, rounds repeat until the reviewer finds nothing serious;
- a draft PR is opened, then it is merged on a green CI `checks` job.

Every round so far found real bugs, such as wrong-mill writes, NaN through guards, and an unaudited rates version. Do not
skip the review.

**Merge.** Use `gh api` REST only (no GraphQL, no `gh pr`).
- Mark the PR ready: `gh api -X POST repos/gnanaprakash-dev108/rightprice/pulls/N/ccr/ready_for_review`.
- Squash-merge, pinning the head commit: `gh api -X PUT .../pulls/N/merge -f merge_method=squash -f sha=<head>`.
- Check runs: `gh api .../commits/<sha>/check-runs`.

**Confirm the deploy.** After the "Build and deploy" run is green:
- `/mcp/health` shows the new `code` time and the tool count;
- the assistant's `deep_health` shows the migrations applied and the errors.

Right after a deploy the old instance may answer for a minute or two, so check again before concluding anything is broken.

**Migrations.** Additive only. Used so far: 020-025 (F2), 030-031 (F0), 040 (Blends), 060 (F2.5). Next free range: 070+.

**Parts plug-in** (docs/adr/0017):
- A new feature is a module with `install`, a `parts.Router` and `tools`.
- It is wired with one line each in server.py, mcp_server.py and check_server.py.
- Every route gets a pinned assistant tool in check_server's `PINNED`, or a `NOT_MIRRORED` entry with a reason.

**CI.** `.github/workflows/checks.yml` runs lint, the server suite in three groups and the browser checks in six shards
(4 Dec 2026; a run of a few blocks uses up to three).
- The six shards are a fixed table, `SHARDS` in check_browser.py; `tools/blocks_check.py` fails unless they hold every
  section exactly once. A new browser section goes in `SECTIONS`, `CHECK_TAGS`, `DEALT_LAST` (for the runs of a few
  blocks, dealt by time) and the shortest shard of `SHARDS`.
- Some sections depend on what an earlier one in their shard did: "2-supplier" needs "2-calc" (once "2-bulk") first, and
  "2-packageb" must not come after "1", "2-calc" or "2-prices". `SHARDS` keeps both; keep them when you move a section.
- A page's checks run for that page (7 Dec 2026): a pull request that changes a check file of `checks/` runs the blocks
  of the parts that call it (worked out by `tools/blocks_check.py`; `--plan FILE` shows it). A new check file must be
  called in a part, or blocks_check fails. Fixtures, the harness and `SHARDS` still run everything.
- Packages (7 Dec 2026): every job installs `requirements-ci.lock` with uv, from a cache. After changing
  `requirements.txt` or `requirements-ci.in`, run `python tools/blocks_check.py --lock` and commit the lock; blocks_check
  fails until you do. Playwright's version is pinned in `requirements-ci.in` and the image tag in checks.yml: change both.

**Deploy.** Since 4 Dec 2026 GitHub builds the packages (antenv, in the App Service's own Python image) once the app setting
`SCM_DO_BUILD_DURING_DEPLOYMENT` is false; while it is true Azure builds them as before. docs/AZURE_DEPLOY.md, "How a
deploy works".

**Local setup.**
- Python: `/home/user/.venv311/bin/python`. Install packages with `VIRTUAL_ENV=/home/user/.venv311 uv pip install X`.
- PostgreSQL: on port 54329. The command to start it after a container restart is in PROGRESS.md.
- Lint: `uvx ruff check .`.
- Checks:
  - `check_engine.py`;
  - `tools/blocks_check.py`;
  - `check_server.py` (about 9 minutes);
  - `check_browser.py` with `RIGHTPRICE_CHECK_SHARD=i/3`, run one at a time.

  Set `RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres` for check_server and check_browser.

**Live assistant access.** The `/mcp` token is a network secret of the cloud environment "rightprice". Plain HTTPS calls
to `/mcp` are authenticated by the proxy. The site's pages are behind Microsoft sign-in, which the build session cannot
pass: ask GP to confirm screens by eye.

## Gotchas met this session

- **Azure's pip resolver can fail** with ResolutionTooDeep and leave the old code live. The OpenTelemetry packages are
  pinned in requirements.txt for this reason. Test a dependency change with a fresh venv and pip before merging.
- **A 5-hour usage limit or a container restart stops all agents.** Resume them with SendMessage; their worktrees and
  commits survive. Restart PostgreSQL afterwards.
- **Don't kill other agents' processes** (pkill on check scripts), and don't commit a builder's in-progress work.
- **The stop hook flags uncommitted changes in builders' worktrees.** That is their work in progress, not yours to commit.
