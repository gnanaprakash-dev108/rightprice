# DEPLOY: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#deploy). Putting the app on Azure and running it on a laptop.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The app setting RIGHTPRICE_DB_POOL (10 Dec 2026, improvement round track 4; not merged)

`docs/AZURE_DEPLOY.md`: the optional app setting `RIGHTPRICE_DB_POOL` (the pages' database connections, default 4, 1 to 20)
and why four suits B1 with the B1ms database (16 at most per process, 32 during a deploy's overlap, of about 35; idle connections closed). Nothing to set on the live site.

## The deploy keeps its packages (10 Dec 2026, branch worktree-agent-af40b0108aad76da5; improvement round, Track 7; not merged)

The deploy workflow caches the built `antenv.tar.gz` (actions/cache) keyed on the build image tag, a hash of
`requirements.txt` and the month (so security fixes still come in monthly). On a hit it skips the virtual env, pip,
`pip check`, compiling `antenv` and packing it (about 94 s); the app's own files are always compiled. On a miss it builds
as before. docs/AZURE_DEPLOY.md says so. Checked: the workflow file parses.

## The faster deploy, the cold review's fixes (4 Dec 2026, PR 67)

- **The packages from the local disk:** the build compiles `antenv` (`compileall`) and packs it as one archive,
  `antenv.tar.gz` (245 MB; `antenv/lib` and `pyvenv.cfg`). The zip has the app, `BUILD` and the archive: about 250 MB and
  406 files instead of 15,700, so Azure unpacks few files to its network share. `startup.sh` unpacks the archive once to
  `/tmp/rightprice-antenv-<build>` (to `.partial`, then moved, marked complete; older ones removed) and puts its
  site-packages first on `PYTHONPATH`, as Oryx runs its own build from `/tmp`. No archive: unchanged. Timed here:
  compiling 17 s, the archive about 25 s, unpacking 4 s, the app answering 7 s after `bash startup.sh`; a second start of
  the same build does not unpack again.
- **The new build, not the old instance:** `BUILD` holds `$GITHUB_SHA`; the app sends it as `X-RightPrice-Build` on every
  answer (BE-Server); the start check in the build image and the check after the deploy both want this commit's id (the
  latter three answers in a row, up to about 10 minutes). On both paths (Azure's build copies `BUILD` too).
- **Unknown setting:** if `SCM_DO_BUILD_DURING_DEPLOYMENT` cannot be read, nothing is deployed (red), no guess.
- `actions/checkout` with `persist-credentials: false` (the build image mounts the checkout). The build image's tag
  `3.11_20261126.1.tuxprod` exists (the registry answered 200 for its manifest, 404 for a made-up tag); a failed pull fails
  the first step (GitHub's shell is `bash -e`), before the Azure sign-in, so nothing is deployed.
- Checked here: actionlint (with shellcheck) clean; the workflow's build, zip, start-check and post-deploy steps run
  locally against a stand-in for Docker on Python 3.11 (pip with the real requirements.txt, 1 min 10 s for the build step;
  zip 251 MB, 406 files, 6 s; the app from the zip answering with the build's id; the post-deploy step passing for the
  right id and failing for another).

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
