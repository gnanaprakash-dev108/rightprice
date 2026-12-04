# DEPLOY: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#deploy). Putting the app on Azure and running it on a laptop.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The faster deploy: packages built on GitHub (4 Dec 2026, branch claude/bold-goldberg-0v4g5t-speed; not merged)

GP approved: build the dependencies on GitHub and deploy without Azure's build, safely. Azure's build (Oryx) ran pip on
every deploy, about 6.5 of the deploy's 8 minutes, and on 3 Dec 2026 gave up with ResolutionTooDeep and left the old code
live.

- `main_rightprice.yml`, now one job: pip installs `requirements.txt` (unchanged, OpenTelemetry pins kept) into `antenv/`
  inside the App Service's own Python 3.11 image (`mcr.microsoft.com/appsvc/python:3.11_20261126.1.tuxprod`: Debian
  bookworm, Python 3.11.18), so compiled packages fit the web app; pip failing fails the run before any deploy. The app
  and `antenv/` are zipped (symlinks left out) and the app is started from the zip in that image with no database:
  `/mcp/health` must answer, or nothing is deployed. The app setting `SCM_DO_BUILD_DURING_DEPLOYMENT`, read with the
  deploy's own Azure sign-in, decides: `false` (or unset) deploys the zip with `clean` (Azure's old build output removed);
  `true`, or a setting that cannot be read, deploys the code without `antenv/` as before. A run by hand can set it
  ("no" / "yes"). With `false` the stack must be `PYTHON|3.11`. Afterwards `/mcp/health` must answer from the app
  (its token-free 401) three times in a row within about 10 minutes, or the run is red. One deploy at a time
  (concurrency). The zip never goes through GitHub's artifact storage (one job).
- `startup.sh`: changes to its own folder; puts `antenv/lib/python3.11/site-packages` first on `PYTHONPATH` when it is
  there for the running Python (Azure's own start script does the same for a venv named `antenv`; `antenv/bin/python`
  points at the build image's Python and is not used); says in the Log stream where the packages came from. Without
  `antenv` it starts the app exactly as before.
- **For GP:** the fast path starts once `SCM_DO_BUILD_DURING_DEPLOYMENT` is `false`: run the workflow by hand with "no: GitHub
  builds them (fast)", or set it in the portal (docs/AZURE_DEPLOY.md, "How a deploy works"). Until then deploys are as
  before. Before reverting the workflow, set it back to `true`.
- Checked here: the workflow parses (PyYAML) and actionlint 1.7.12 with shellcheck finds nothing; the build simulated on
  Python 3.11.18 (pip install -r requirements.txt into a fresh venv: 25 s, 573 MB, 15,426 files; the zip 207 MB,
  15,719 files, 18 s); unzipped elsewhere and started with `bash startup.sh` on a bare Python 3.11 with no packages of its
  own: `/mcp/health` answered `ok` with 128 tools in 5 s, and 401 "A token is needed" without the token; `startup.sh`
  without `antenv` started the app as before. Not checked here (no Docker, no Azure access): the App Service image
  itself, Azure's unpacking time, and whether the deploy's Azure identity may set the app setting.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`main_rightprice.yml`, `startup.sh`, `Start RightPrice.bat`, `AZURE_DEPLOY.md`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [MCP server (26 Nov, pull request 21)](BE-Assistant.md#mcp-server-26-nov-pull-request-21) (BE-Assistant)
- [NEXT: the rebuild in six stages (agreed with GP on 27 Nov; stage 1 built, pull request 24)](../HISTORY.md#next-the-rebuild-in-six-stages-agreed-with-gp-on-27-nov-stage-1-built-pull-request-24) (history)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [What GP asked for on 26 Nov: five builds, one by one (all five are built)](../HISTORY.md#what-gp-asked-for-on-26-nov-five-builds-one-by-one-all-five-are-built) (history)
