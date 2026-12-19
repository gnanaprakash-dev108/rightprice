"""Checks that docs/BLOCKS.md, the map of RightPrice's named blocks, still fits the repository: every file git keeps is
listed in exactly one block, every file listed is there, and every block has its note (docs/blocks/<NAME>.md, its
history) and every note is a block's. Run: python tools/blocks_check.py   It must print ALL OK.

How the map is read: a block is a heading "### <NAME>" (FE-..., BE-..., DB-..., or TOOLS, CHECKS, DEPLOY, DOCS, DATA); its
files are the list after its "**Files:**" line, one "- `path`" a line (anything after the closing ` is a note). A path
ending in "/" stands for every file under that folder. A file marked "*(with the split)*" is one the front-end split
brings (web/rightcost.js split into web/shell-base.js and web/pages/rightcost-*.js): until that branch is merged it may be
missing, and once it is there the mark should go (said, not failed). The page labels' table is checked in a browser by
check_browser.py (section "blocks"), against web/pages/blocks.js.

Named blocks, step 2 (GP, 1 Dec 2026): every check of check_server.py and check_browser.py is tagged with the blocks it
covers (their tables CHECK_TAGS: a part of the run, its blocks; CHECK_NEEDS: the parts another part sets its data up
on), and a run can be limited to some blocks: RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost runs only the parts
tagged with them, the parts those need, and the smoke test (SMOKE: every page opened once, every GET address asked once,
the example fabric costed), which always runs. Not set: everything, as before. This file also checks the tables (every
block named is a block of the map, every FE-, BE- and DB- block has checks, each block's "Check tags" line in the map
says what the tables say) and, for GitHub's checks, works out which blocks a change touches:
    python tools/blocks_check.py --changed [FILE ...]   the blocks of the files changed (no FILE: git diff origin/main...HEAD)
    python tools/blocks_check.py --plan [FILE ...]      what GitHub runs for that change (a full run, or those blocks)
    python tools/blocks_check.py --tags                 each block's "Check tags" line, as the tables give it
    python tools/blocks_check.py --lock                 requirements-ci.lock made again (uv) after requirements.txt changed
GP, 7 Dec 2026: a check file of checks/ counts toward the blocks of the parts that call it (check_file_blocks), a change
to check_server.py's or check_browser.py's tables alone toward the parts changed (table_change_blocks); every job of
GitHub's checks installs requirements-ci.lock, and this file fails when the lock is older than requirements.txt, or when
its pins were edited by hand (the lock records their own hash). One block per page (GP, 7 Dec 2026): web/pages/blocks.js
names each page address, Right cost tab and New cost tab with a block of the map, never two with the same block
(page_block_problems)."""
import ast
import functools
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(HERE, "docs", "BLOCKS.md")
NAME = re.compile(r"^### ((?:FE|BE|DB)-[A-Za-z-]+|TOOLS|CHECKS|DEPLOY|DOCS|DATA)\s*$")
COMING = "*(with the split)*"


def blocks(text):
    """{block: [(path, coming)]} from the map, in its order."""
    out, name, in_files = {}, None, False
    for line in text.splitlines():
        m = NAME.match(line)
        if m:
            name, in_files = m.group(1), False
            if name in out:
                raise SystemExit(f"docs/BLOCKS.md names the block {name} twice")
            out[name] = []
            continue
        if line.startswith("## "):
            name, in_files = None, False
            continue
        if name is None:
            continue
        if line.startswith("**Files:**"):
            in_files = True
            continue
        if line.startswith("**"):
            in_files = False
            continue
        f = re.match(r"^- `([^`]+)`(.*)$", line)
        if in_files and f:
            out[name].append((f.group(1), COMING in f.group(2)))
    return out


SMOKE = "SMOKE"            # the smoke test: not a block of the map, a tag every limited run runs
TAGGED = ("check_server.py", "check_browser.py")
# a change to any of these runs everything (the data's shape, the checks themselves, how the app is put up, the data)
# FE-Shell and FE-Kit are on every page (7 Dec 2026, one block a page): their checks are every browser section, so a
# change to them takes GitHub's full six-shard run rather than every section crowded into three shards
FULL_BLOCKS = ("CHECKS", "DEPLOY", "DATA", "TOOLS", "FE-Shell", "FE-Kit")
MOST_BLOCKS = 6             # a change touching more blocks than this runs everything
FULL_LABEL = "full-checks"  # a pull request with this label runs everything


def _map_text():
    with open(MAP, encoding="utf8") as f:
        return f.read()


def block_names():
    """The blocks of the map, in its order."""
    return list(blocks(_map_text()))


def chosen_blocks(raw=None):
    """RIGHTPRICE_CHECK_BLOCKS as a set of block names (SMOKE alone allowed), or None when not set (everything)."""
    raw = os.environ.get("RIGHTPRICE_CHECK_BLOCKS", "") if raw is None else raw
    got = {x.strip() for x in raw.split(",") if x.strip()}
    if not got:
        return None
    bad = sorted(got - set(block_names()) - {SMOKE})
    if bad:
        raise SystemExit(f"RIGHTPRICE_CHECK_BLOCKS: {', '.join(bad)} is no block of docs/BLOCKS.md")
    return got


def _read(name, src=None):
    """A file's text: from `src` ({path: text}, the self-checks' made-up files) when it has it, else from the repository."""
    if src is not None and name in src:
        return src[name]
    with open(os.path.join(HERE, name), encoding="utf8") as f:
        return f.read()


@functools.lru_cache(maxsize=64)
def _parse(text):
    """A Python file's text parsed (kept: the plan reads check_server.py's 6,000 lines more than once)."""
    return ast.parse(text)


def tables(name, src=None):
    """A check file's CHECK_TAGS (part: its blocks), CHECK_NEEDS (part: the parts it needs) and SECTIONS (check_browser:
    part: seconds), read from the file without running it."""
    tree = _parse(_read(name, src))
    out = {"CHECK_TAGS": {}, "CHECK_NEEDS": {}, "SECTIONS": {}, "PARTS": (), "SHARDS": (), "DEALT_LAST": ()}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in out:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


def run_parts(tags, needs, chosen):
    """The parts a run runs: all (chosen None), or those tagged with a chosen block or SMOKE, and what they need."""
    if chosen is None:
        return set(tags)
    run = {u for u, b in tags.items() if SMOKE in b or chosen & set(b)}
    todo = list(run)
    while todo:
        for n in needs.get(todo.pop(), ()):
            if n not in run:
                run.add(n)
                todo.append(n)
    return run


class Tags:
    """Which blocks each check of a check file covers, and which of its parts a run runs. A check file sets the part
    it is in (unit(), which says whether that part runs); each check it then makes is tagged with that part's blocks
    (seen()). A check made outside any part is untagged, and report() fails the run for it."""
    RESERVED = "tags"           # report()'s own check: CHECKS and SMOKE, always run

    def __init__(self, tags, needs=None):
        self.tags, self.needs = dict(tags), dict(needs or {})
        self.tags[self.RESERVED] = ["CHECKS", SMOKE]
        self.chosen = chosen_blocks()
        self.run = run_parts(self.tags, self.needs, self.chosen)
        self.now, self.untagged, self.counted = None, [], {}

    def unit(self, name):
        """From here on the checks are part `name`'s; whether it runs."""
        if name not in self.tags:
            raise SystemExit(f"{name!r} is not in this file's CHECK_TAGS: every part of the checks is tagged with its blocks")
        self.now = name
        return name in self.run

    def wanted(self, name):
        return name in self.run

    def block(self, name):
        """Whether a run includes the block `name` (everything when no block was chosen): for a part that walks pages, each
        page of its own block."""
        return self.chosen is None or name in self.chosen

    def seen(self, check_name):
        if self.now is None:
            self.untagged.append(check_name)
        else:
            self.counted[self.now] = self.counted.get(self.now, 0) + 1

    def describe(self):
        if self.chosen is None:
            return "Blocks: all (RIGHTPRICE_CHECK_BLOCKS not set): every part runs"
        parts = [u for u in self.tags if u in self.run and u != self.RESERVED]
        return f"Blocks chosen: {', '.join(sorted(self.chosen))}; the parts run (with the smoke test and what they need): {', '.join(parts)}"

    def report(self, check):
        self.now = self.RESERVED
        check("Every check that ran is tagged with a block of docs/BLOCKS.md (its part's CHECK_TAGS)", not self.untagged,
              ("untagged: " + "; ".join(self.untagged[:5])) if self.untagged else "")
        print(f"   (checks by part: {', '.join(f'{u} {n}' for u, n in self.counted.items() if u != self.RESERVED)})")


def block_of(mapped=None):
    """{file git keeps: its block}."""
    mapped = mapped or blocks(_map_text())
    files, owner = set(tracked()), {}
    for name, entries in mapped.items():
        for path, _ in entries:
            for p in (sorted(p for p in files if p.startswith(path)) if path.endswith("/") else [path]):
                owner.setdefault(p, name)
    return owner


def changed_files(args):
    """The files a change touches: those given, or git diff --name-only <base>...HEAD (base: RIGHTPRICE_BASE, or origin/main)."""
    if args:
        return [a.strip() for a in args if a.strip()]
    base = os.environ.get("RIGHTPRICE_BASE", "origin/main")
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout
    return [x for x in out.splitlines() if x.strip()]


def changed_blocks(files, mapped=None):
    """{block: [files]} for the files changed; a file in no block (new, or removed from the map) under "(not in the map)"."""
    mapped = mapped or blocks(_map_text())
    owner, out = block_of(mapped), {}
    for f in files:
        name = owner.get(f)
        if name is None:            # a file deleted by the change: the block that lists it (or its folder)
            name = next((n for n, entries in mapped.items() for p, _ in entries if f == p or (p.endswith("/") and f.startswith(p))), None)
        out.setdefault(name or "(not in the map)", []).append(f)
    return out


# A page's checks belong to that page (GP, 7 Dec 2026). A check file of checks/ (checks/<feature>_checks.py,
# checks/<feature>_browser.py, ...) runs only inside the parts of check_server.py and check_browser.py that call it
# (an "if TAGS.unit(part):" or "if run_section(part):", or the rest of a function after "TAGS.unit(part)"), directly or
# through another check file that imports it. A change to it counts toward the blocks those parts are tagged with
# (CHECK_TAGS), like a change to the page itself, instead of CHECKS. Worked out from the files, so nothing is kept by
# hand: a check file used by no part, or used outside any part (by the harness itself), fails this file's checks (no
# part) or runs every check (the harness). What stays shared runs every check: SHARED_CHECKS below, check_server.py and
# check_browser.py themselves (except a change to their tables alone, below), check_engine.py, this file, the workflow.
SHARED_CHECKS = ("checks/fixtures/",            # the made-up data and certificates every part runs on
                 "checks/golden_costing.py",    # run by check_engine.py and the lint job, in no part
                 "checks/fast_resolve.py",      # run by check_engine.py (track 3), in no part
                 "checks/cost_table_checks.py",     # run by check_engine.py (GP's cost table, 14 Dec 2026), in no part
                 "checks/count_reader_checks.py",   # run by check_engine.py (the one count reader, 15 Dec 2026), in no part
                 "checks/situations_checks.py",     # run by check_engine.py (GP's path finder, S1 to S64, 16 Dec 2026), in no part
                 "checks/own_figures_checks.py")    # run by check_engine.py (every element's figures, 19 Dec 2026), in no part
HARNESS = "(the harness)"           # a check file used outside any part: every check
TABLES = ("SECTIONS", "CHECK_TAGS", "CHECK_NEEDS", "DEALT_LAST", "SHARDS")


def check_modules(files):
    """{module name: path} of the check files of checks/ that belong to the parts that call them."""
    return {os.path.basename(f)[:-3]: f for f in files if f.startswith("checks/") and f.endswith(".py")
            and not f.startswith(SHARED_CHECKS) and f not in SHARED_CHECKS and "/" not in f[len("checks/"):]}


def _module_named(node, mods):
    """The check module an expression is, or None: a module's name, __import__("checks.<m>") or "<m>", and .<m> of it."""
    if isinstance(node, ast.Name):
        return node.id if node.id in mods else None
    if isinstance(node, ast.Attribute):
        return node.attr if node.attr in mods else _module_named(node.value, mods)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "__import__" and node.args
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
        m = node.args[0].value.split(".")[-1]
        return m if m in mods else None
    return None


def _part_called(node):
    """The part a test or a statement starts: TAGS.unit("x") or run_section("x") with a literal name, else None."""
    if isinstance(node, ast.Expr):
        node = node.value
    if (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)
            and ((isinstance(node.func, ast.Attribute) and node.func.attr == "unit") or (isinstance(node.func, ast.Name) and node.func.id == "run_section"))):
        return node.args[0].value
    return None


def module_parts(text, mods):
    return _module_parts(text, frozenset(mods))


@functools.lru_cache(maxsize=64)
def _module_parts(text, mods):
    """{check module: the parts of a check_server.py / check_browser.py text that use it (HARNESS: used outside any part)}.
    An import of a module, or a name given to it (f25 = __import__("checks.negotiate_checks").negotiate_checks), is not a
    use; what is done with it is, in the part it is done in."""
    tree = _parse(text)
    names = {m: m for m in mods}
    for node in ast.walk(tree):         # the names given to a module anywhere in the file
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            m = _module_named(node.value, mods)
            if m:
                names[node.targets[0].id] = m
    out = {}

    def used(m, part):
        out.setdefault(m, set()).add(part or HARNESS)

    def visit(node, part):
        if isinstance(node, ast.Name) and node.id in names:
            used(names[node.id], part)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.split(".")[-1] in mods \
                and node.value in (node.value.split(".")[-1], "checks." + node.value.split(".")[-1]):
            used(node.value.split(".")[-1], part)
        for _, value in ast.iter_fields(node):
            if isinstance(value, list) and value and all(isinstance(v, ast.stmt) for v in value):
                walk(value, part)
            elif isinstance(value, list):
                for v in value:
                    if isinstance(v, ast.AST):
                        visit(v, part)
            elif isinstance(value, ast.AST):
                visit(value, part)

    def walk(stmts, part):
        for st in stmts:
            if isinstance(st, ast.Expr) and _part_called(st):
                part = _part_called(st)             # the rest of this block of statements is that part's
                continue
            if isinstance(st, (ast.Import, ast.ImportFrom)):
                continue
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and _module_named(st.value, mods):
                continue
            if isinstance(st, ast.If) and _part_called(st.test):
                walk(st.body, _part_called(st.test))
                walk(st.orelse, part)
                continue
            visit(st, part)

    walk(tree.body, None)
    return out


def module_imports(text, mods):
    return _module_imports(text, frozenset(mods))


@functools.lru_cache(maxsize=64)
def _module_imports(text, mods):
    """The check modules a check file imports or names."""
    got = set()
    for node in ast.walk(_parse(text)):
        if isinstance(node, ast.Import):
            got |= {a.name.split(".")[-1] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            got |= {(node.module or "").split(".")[-1]} | {a.name for a in node.names}
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            got.add(node.value.split(".")[-1])
        elif isinstance(node, ast.Name):
            got.add(node.id)
        elif isinstance(node, ast.Attribute):
            got.add(node.attr)
    return got & set(mods)


def check_file_parts(files=None, src=None):
    """{check file: {(check_server.py | check_browser.py, part), ...}} for the check files of checks/: the parts that use
    it, directly or through the check files that import it; (file, HARNESS) when used outside any part."""
    mods = check_modules((tracked() if files is None else list(files)) + sorted(src or ()))
    direct = {m: set() for m in mods}
    for f in TAGGED:
        for m, parts in module_parts(_read(f, src), mods).items():
            direct[m] |= {(f, p) for p in parts}
    imports = {a: module_imports(_read(mods[a], src), mods) for a in mods}
    users = {m: {a for a in mods if a != m and m in imports[a]} for m in mods}
    out = {}
    for m in mods:
        seen, todo, got = {m}, [m], set()
        while todo:
            x = todo.pop()
            got |= direct[x]
            for a in users[x] - seen:
                seen.add(a)
                todo.append(a)
        out[mods[m]] = got
    return out


def _cover(parts, src=None):
    """The blocks a change to a check file used by these parts counts toward: each part's blocks, a part's skipped when
    the blocks already taken run it (the AI assistant's part, tagged with 15 BE- blocks, runs with any of them)."""
    tags = {f: tables(f, src)["CHECK_TAGS"] for f in TAGGED}
    got = set()
    for f, p in sorted(parts, key=lambda fp: (len(tags[fp[0]].get(fp[1], ())), fp)):
        b = set(tags[f].get(p, ())) - {SMOKE}
        if not b & got:
            got |= b
    return got


def check_file_blocks(path, files=None, src=None):
    """The blocks a change to this check file counts toward, or None when it runs every check (shared, used outside any
    part or by no part)."""
    parts = check_file_parts(files, src).get(path)
    if not parts or any(p == HARNESS for _, p in parts):
        return None
    return _cover(parts, src) or None


def _base_text(path):
    """The file as it is where the change starts (the merge base of RIGHTPRICE_BASE, or origin/main, and HEAD), or None."""
    base = os.environ.get("RIGHTPRICE_BASE", "origin/main")
    try:
        mb = subprocess.run(["git", "merge-base", base, "HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
        return subprocess.run(["git", "show", f"{mb}:{path}"], cwd=HERE, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, OSError):
        return None


def _split_tables(text):
    """(the tables of TABLES, the rest of the file as the parser reads it: comments and spacing left out)."""
    tabs, rest = {}, []
    for node in _parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in TABLES:
            tabs[node.targets[0].id] = ast.literal_eval(node.value)
        else:
            rest.append(ast.dump(node))
    return tabs, rest


def table_change_blocks(path, base_text, head_text):
    """For check_server.py or check_browser.py: the blocks a change that only registers parts in its tables counts
    toward (the parts whose entry in SECTIONS, CHECK_TAGS, CHECK_NEEDS or DEALT_LAST changed, their blocks before and
    after), or None when anything else changed (every check). SHARDS is used only by the full run, which a run of a few
    blocks never exercises: a change to it runs every check. A change to comments alone counts toward no block."""
    if base_text is None:
        return None
    try:
        (bt, brest), (ht, hrest) = _split_tables(base_text), _split_tables(head_text)
    except (SyntaxError, ValueError):
        return None
    if brest != hrest or bt.get("SHARDS") != ht.get("SHARDS") or set(bt) != set(ht):
        return None
    b, h = bt.get("SECTIONS", {}), ht.get("SECTIONS", {})
    if [k for k in b if k in h] != [k for k in h if k in b]:
        return None             # the sections' order (a run of a few blocks deals them out by it)
    changed = set()
    for name in ("SECTIONS", "CHECK_TAGS", "CHECK_NEEDS"):
        b, h = bt.get(name, {}), ht.get(name, {})
        changed |= {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
    changed |= set(bt.get("DEALT_LAST", ())) ^ set(ht.get("DEALT_LAST", ()))
    got = set()
    for p in changed:
        tagged = set(bt.get("CHECK_TAGS", {}).get(p, ())) | set(ht.get("CHECK_TAGS", {}).get(p, ()))
        if not tagged:
            return None
        got |= tagged - {SMOKE}
    return got


def check_file_problems(files=None, src=None):
    """Every check file of checks/ is used by a part of check_server.py or check_browser.py (so a change to it runs the
    right blocks), or listed in SHARED_CHECKS."""
    out = []
    for f, parts in sorted(check_file_parts(files, src).items()):
        if not parts:
            out.append(f"{f} is called in no part of check_server.py or check_browser.py (an \"if TAGS.unit(...)\" or \"if run_section(...)\"), "
                       "so no block owns its checks: call it there, or add it to SHARED_CHECKS in tools/blocks_check.py (a change to it then runs every check)")
    return out


# Faster start for GitHub's jobs (GP, 7 Dec 2026): every job installs the same pinned packages, requirements-ci.lock,
# made from requirements-ci.in (requirements.txt and the checks' own tools) by uv, so nothing is resolved on GitHub and
# the downloads come from uv's cache. The deploy still reads requirements.txt alone. The lock records what it was made
# from; this file fails when requirements.txt or requirements-ci.in changed and the lock was not made again, and when
# Playwright's version in the lock is not the browser jobs' image's.
LOCK_IN, LOCK = "requirements-ci.in", "requirements-ci.lock"
LOCK_FROM = ("requirements.txt", LOCK_IN)
WORKFLOW = ".github/workflows/checks.yml"


def lock_inputs_hash(src=None):
    """sha256 of what the lock is made from (line ends as on Linux, so a Windows checkout gives the same)."""
    h = hashlib.sha256()
    for f in LOCK_FROM:
        h.update(f.encode() + b"\0" + _read(f, src).replace("\r\n", "\n").encode("utf8") + b"\0")
    return h.hexdigest()


def lock_body_hash(text):
    """sha256 of the lock's pins (every line after its header of # lines), line ends as on Linux: a pin edited by hand
    changes it, so the lock must be made again with --lock (the cold review of 7 Dec 2026)."""
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines) and lines[i].startswith("# "):
        i += 1
    return hashlib.sha256("\n".join(lines[i:]).encode("utf8")).hexdigest()


def make_lock():
    """requirements-ci.lock made again with uv (every Python the jobs use: 3.11 on the runner, 3.12 in Playwright's image)."""
    import shutil
    uv = shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")
    out = subprocess.run([uv, "pip", "compile", LOCK_IN, "--universal", "--python-version", "3.11", "--quiet", "--no-header"],
                         cwd=HERE, capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f"uv pip compile failed:\n{out.stderr}")
    head = (f"# GitHub's checks' packages, every one pinned (never the deploy's: that reads requirements.txt).\n"
            f"# Made by: python tools/blocks_check.py --lock   (uv pip compile {LOCK_IN} --universal --python-version 3.11)\n"
            f"# from: {' '.join(LOCK_FROM)} sha256 {lock_inputs_hash()}\n"
            f"# pins: sha256 {lock_body_hash(out.stdout)}\n")
    with open(os.path.join(HERE, LOCK), "w", encoding="utf8", newline="\n") as f:
        f.write(head + out.stdout)
    print(f"{LOCK} made: {sum(1 for x in out.stdout.splitlines() if x and not x.startswith((' ', '#')))} packages")
    return 0


def _pin(text, name):
    """The versions `name==...` is pinned to in a requirements text."""
    return set(re.findall(rf"^{re.escape(name)}==([^\s;#]+)", text, re.M))


def lock_problems(src=None):
    """The lock made from requirements.txt and requirements-ci.in as they are now; Playwright the same in the lock, its
    input and every Playwright image of the workflow."""
    try:
        lock = _read(LOCK, src)
    except OSError:
        return [f"{LOCK} is missing: python tools/blocks_check.py --lock"]
    out = []
    got = re.search(r"^# from: .* sha256 ([0-9a-f]{64})$", lock, re.M)
    if not got or got.group(1) != lock_inputs_hash(src):
        out.append(f"{LOCK} was not made again after {' or '.join(LOCK_FROM)} changed: run python tools/blocks_check.py --lock "
                   "(needs uv) and commit it")
    pins = re.search(r"^# pins: sha256 ([0-9a-f]{64})$", lock, re.M)
    if not pins or pins.group(1) != lock_body_hash(lock):
        out.append(f"{LOCK} was edited by hand (its pins are not what --lock made): run python tools/blocks_check.py --lock "
                   "(needs uv) and commit it")
    want = _pin(_read(LOCK_IN, src), "playwright")
    images = set(re.findall(r"mcr\.microsoft\.com/playwright/python:v([0-9.]+)", _read(WORKFLOW, src)))
    if len(want) != 1 or _pin(lock, "playwright") != want or images != want:
        out.append(f"Playwright's version differs: {LOCK_IN} {sorted(want)}, {LOCK} {sorted(_pin(lock, 'playwright'))}, "
                   f"the images of {WORKFLOW} {sorted(images)} (change them together)")
    return out


# The self-checks of the plan (7 Dec 2026), on made-up files given as `src`, so they never depend on today's tables.
_FAKE_BROWSER = '''
SECTIONS = {"smoke": 90, "1": 100, "2-prices": 60, "fablib": 60}
DEALT_LAST = ("fablib",)
SHARDS = (("smoke", "1"), ("2-prices", "fablib"))
CHECK_TAGS = {"setup": ["SMOKE"], "smoke": ["SMOKE", "FE-Shell"], "1": ["FE-Shell", "FE-Market-Yarn"], "2-prices": ["FE-Market-Yarn"],
              "fablib": ["FE-Purchases-FabLibrary", "BE-FabLibrary"]}
CHECK_NEEDS = {}
import fablib_browser
import orphan_browser


def main():
    TAGS.unit("setup")
    if run_section("smoke"):
        pass
    if run_section("2-prices"):
        pass
    if run_section("fablib"):
        fablib_browser.run(data, check)
'''
_FAKE_SERVER = '''
CHECK_TAGS = {"smoke": ["SMOKE", "BE-Engine"], "suite": ["SMOKE", "CHECKS"]}
CHECK_NEEDS = {}
PARTS = ("suite",)
'''


def self_check_problems():
    """The plan, on made-up check files: a change to one page's check file alone runs that page's blocks (its sections and
    the smoke test); a fixture or a change to the harness runs everything; a change to the tables alone runs the blocks
    of the parts changed (SHARDS: everything); a check file used by no part fails these checks. And, on the real files,
    each check file's plan runs every part that uses it."""
    out = []
    fake = {"check_browser.py": _FAKE_BROWSER, "check_server.py": _FAKE_SERVER, "checks/fablib_browser.py": "def run(data, check):\n    pass\n",
            "checks/orphan_browser.py": "def run(data, check):\n    pass\n"}
    mapped = blocks(_map_text())
    mapped["CHECKS"] = mapped["CHECKS"] + [("checks/fablib_browser.py", False), ("checks/orphan_browser.py", False)]

    def want(what, p, mode, blocks_=None, sections=None):
        if p["mode"] != mode or (blocks_ is not None and p["blocks"] != blocks_) or (sections is not None and p["parts"].get("check_browser.py") != sections):
            out.append(f"self-check: {what} should plan {mode} {blocks_ or ''} {sections or ''}, not {p['mode']} {p['blocks']} {p['parts']} ({p['why']})")

    want("a change to checks/fablib_browser.py alone (section fablib, FE-Purchases-FabLibrary and BE-FabLibrary)",
         plan(["checks/fablib_browser.py"], mapped=mapped, src=fake), "blocks", "BE-FabLibrary,FE-Purchases-FabLibrary", ["smoke", "fablib"])
    want("checks/fablib_browser.py with the page it checks (web/pages/purchases-fab-library.js)",
         plan(["checks/fablib_browser.py", "web/pages/purchases-fab-library.js"], mapped=mapped, src=fake), "blocks", "BE-FabLibrary,FE-Purchases-FabLibrary")
    want("a fixture (checks/fixtures/made_up.py)", plan(["checks/fixtures/made_up.py"]), "full")
    want("a check file used by no part (checks/orphan_browser.py)", plan(["checks/orphan_browser.py"], mapped=mapped, src=fake), "full")
    if not any("checks/orphan_browser.py" in x for x in check_file_problems(src=fake)):
        out.append("self-check: a check file used by no part (checks/orphan_browser.py) should fail tools/blocks_check.py")
    if any("checks/fablib_browser.py" in x for x in check_file_problems(src=fake)):
        out.append("self-check: checks/fablib_browser.py, used by the section fablib, should not fail tools/blocks_check.py")
    used_outside = dict(fake, **{"check_browser.py": _FAKE_BROWSER + "\nfablib_browser.prepare()\n"})
    want("a check file the harness uses outside any part", plan(["checks/fablib_browser.py"], mapped=mapped, src=used_outside), "full")
    base = {"check_browser.py": _FAKE_BROWSER}
    for what, head, mode, bl in (
            ("check_browser.py, a change to its harness code", _FAKE_BROWSER.replace("        pass\n", "        print('x')\n", 1), "full", None),
            ("check_browser.py, the seconds of the section fablib in SECTIONS alone", _FAKE_BROWSER.replace('"fablib": 60}', '"fablib": 75}'),
             "blocks", "BE-FabLibrary,FE-Purchases-FabLibrary"),
            ("check_browser.py, a block added to the section 2-prices in CHECK_TAGS alone",
             _FAKE_BROWSER.replace('"2-prices": ["FE-Market-Yarn"]', '"2-prices": ["FE-Market-Yarn", "BE-Rates"]'), "blocks", "BE-Rates,FE-Market-Yarn"),
            ("check_browser.py, a comment alone", _FAKE_BROWSER.replace("CHECK_NEEDS = {}", "CHECK_NEEDS = {}    # none"), "blocks", SMOKE),
            ("check_browser.py, a section moved to another shard in SHARDS", _FAKE_BROWSER.replace('("smoke", "1"), ("2-prices", "fablib")',
                                                                                                  '("smoke", "1", "2-prices"), ("fablib",)'), "full", None),
            ("check_browser.py, the sections' order in SECTIONS", _FAKE_BROWSER.replace('"2-prices": 60, "fablib": 60', '"fablib": 60, "2-prices": 60'),
             "full", None)):
        if head == _FAKE_BROWSER:
            out.append(f"self-check: {what}: the made-up change changed nothing")
        want(what, plan(["check_browser.py"], mapped=mapped, src=dict(fake, **{"check_browser.py": head}), base_src=base), mode, bl)
    # the real check files: when a change to one alone runs a few blocks, every part that uses it runs
    for f, parts in sorted(check_file_parts().items()):
        p = plan([f])
        if p["mode"] != "blocks":
            continue
        jobs = ",".join(j["parts"] for j in p["server"]).split(",")
        for tf, part in sorted(parts):
            ran = part in p["parts"].get(tf, ()) and (tf != "check_server.py" or part not in ("forecast", "access", "assistant", "connector", "move", "layer") or part in jobs)
            if not ran:
                out.append(f"self-check: a change to {f} alone plans {p['blocks']}, which does not run {tf}'s part {part} that uses it")
    if not lock_problems({"requirements.txt": _read("requirements.txt") + "made-up-package>=1\n"}):
        out.append("self-check: requirements.txt changed without the lock made again should fail tools/blocks_check.py")
    hand = re.sub(r"^(\w[\w.-]*)==([^\s;#]+)", lambda m: f"{m.group(1)}=={m.group(2)}.1", _read(LOCK), count=1, flags=re.M)
    if not any("edited by hand" in x for x in lock_problems({LOCK: hand})):
        out.append("self-check: a pin of the lock edited by hand should fail tools/blocks_check.py")
    return out


def changed_with_checks(files, mapped=None, src=None, base_src=None):
    """changed_blocks(), with the check files of checks/ (and a change to check_server.py's or check_browser.py's tables
    alone) moved from CHECKS to the blocks they count toward; and {file: those blocks}."""
    by, moved = changed_blocks(files, mapped), {}
    mods = set(check_modules(tracked() + sorted(src or ())).values())
    for f in list(by.get("CHECKS", [])):
        try:
            if f in TAGGED:
                base = base_src[f] if base_src is not None and f in base_src else _base_text(f)
                got = table_change_blocks(f, base, _read(f, src))
            else:
                got = check_file_blocks(f, src=src) if f in mods else None
        except (OSError, SyntaxError, ValueError):
            got = None          # deleted, or does not parse: every check
        if got is None:
            continue
        moved[f] = sorted(got)
        by["CHECKS"].remove(f)
        for x in got:
            by.setdefault(x, []).append(f)
    if not by.get("CHECKS"):
        by.pop("CHECKS", None)
    return by, moved


def plan(files, event="pull_request", labels=(), mapped=None, src=None, base_src=None):
    """What GitHub's checks run for a change: {"mode": "full" | "blocks", "why", "blocks", "server": [job, ...],
    "shards": ["i/n", ...], "screens", "parts": {file: [parts run]}, "check_files": {check file: the blocks it counts
    toward}}. mapped, src and base_src stand in for the map, files and the files where the change starts (self-checks)."""
    by, moved = changed_with_checks(files, mapped, src, base_src)
    names = sorted(by)
    why = None
    if event != "pull_request":
        why = f"a {event} run (every push to main, the nightly run and a run by hand check everything)"
    elif FULL_LABEL in labels:
        why = f"the pull request has the label {FULL_LABEL}"
    elif "docs/BLOCKS.md" in files:
        why = "the map itself changed (docs/BLOCKS.md decides which checks run)"
    else:
        wide = [n for n in names if n.startswith("DB-") or n in FULL_BLOCKS or n == "(not in the map)"]
        if wide:
            why = f"it touches {', '.join(wide)}"
        elif len([n for n in names if n != "DOCS"]) > MOST_BLOCKS:
            why = f"it touches {len(names)} blocks (more than {MOST_BLOCKS})"
    # four jobs (10 Dec 2026): the yarn forecast's checks, the suite's longest part, in a job of their own
    full_server = [{"parts": "suite", "engine": True}, {"parts": "forecast"}, {"parts": "assistant"}, {"parts": "access,connector,move,layer"}]
    if why:         # every browser section, in check_browser.py's fixed shards (six since 4 Dec 2026)
        n = len(tables("check_browser.py", src)["SHARDS"]) or 3
        return {"mode": "full", "why": why, "blocks": "", "changed": names, "server": full_server,
                "shards": [f"{i}/{n}" for i in range(1, n + 1)], "screens": False, "parts": {}, "check_files": moved}
    chosen = {n for n in names if n != "DOCS"} or {SMOKE}
    s, b = tables("check_server.py", src), tables("check_browser.py", src)
    srv = run_parts(s["CHECK_TAGS"], s["CHECK_NEEDS"], chosen)
    brw = run_parts(b["CHECK_TAGS"], b["CHECK_NEEDS"], chosen)
    parts = [p for p in ("forecast", "access", "assistant", "connector") if p in srv]          # the suite runs always: the smoke test is in it
    server = [{"parts": "suite", "engine": True}] + ([{"parts": ",".join(parts)}] if parts else [])
    secs = [x for x in b["SECTIONS"] if x in brw]
    weight = sum(b["SECTIONS"][x] for x in secs)
    n = max(1, min(3, len(secs), -(-weight // 240)))
    why = f"only {', '.join(names) or 'files of no block'} changed"
    if moved:
        why += f" (checks counted toward the blocks they check: {', '.join(moved)})"
    return {"mode": "blocks", "why": why, "blocks": ",".join(sorted(chosen)), "changed": names,
            "server": server, "shards": [f"{i}/{n}" for i in range(1, n + 1)], "screens": any(x.startswith("FE-") for x in chosen),
            "parts": {"check_server.py": sorted(p for p in srv if p in s["CHECK_TAGS"]), "check_browser.py": secs}, "check_files": moved}


def tag_lines():
    """{block: its "Check tags" line}: the parts of check_server.py and check_browser.py tagged with it."""
    out = {}
    per = {f: tables(f)["CHECK_TAGS"] for f in TAGGED}
    for name in block_names():
        got = [f"{f.split('.')[0]}: {', '.join(u for u, b in per[f].items() if name in b)}" for f in TAGGED if any(name in b for b in per[f].values())]
        if name.startswith(("DB-",)) or name in FULL_BLOCKS:
            got.append("a change here runs every check")
        out[name] = "; ".join(got) or "none of its own (a change here runs the smoke test)"
    return out


def tag_problems(mapped):
    """The tables against the map: every block they name is a block (or SMOKE); every FE-, BE- and DB- block has checks;
    each part's needs are parts; each block's "**Check tags:**" line is what the tables say."""
    problems = []
    names = set(mapped)
    for f in TAGGED:
        t = tables(f)
        if not t["CHECK_TAGS"]:
            problems.append(f"{f} has no CHECK_TAGS table")
        for u, bl in t["CHECK_TAGS"].items():
            if not bl:
                problems.append(f"{f}: the part {u} is tagged with no block")
            for x in bl:
                if x not in names and x != SMOKE:
                    problems.append(f"{f}: the part {u} is tagged {x}, which is no block of the map")
        for u, ns in t["CHECK_NEEDS"].items():
            for x in [u] + list(ns):
                if x not in t["CHECK_TAGS"]:
                    problems.append(f"{f}: CHECK_NEEDS names {x}, which is not in its CHECK_TAGS")
        if f == "check_browser.py" and set(t["SECTIONS"]) | {"setup"} != set(t["CHECK_TAGS"]):
            problems.append(f"{f}: SECTIONS (and setup) and CHECK_TAGS name different sections: {sorted((set(t['SECTIONS']) | {'setup'}) ^ set(t['CHECK_TAGS']))}")
        if f == "check_browser.py":         # GitHub's full run: the shards together run every section exactly once
            seen = [x for sh in t["SHARDS"] for x in sh]
            if not t["SHARDS"]:
                problems.append(f"{f} has no SHARDS table")
            for x in sorted(set(seen)):
                if seen.count(x) > 1:
                    problems.append(f"{f}: SHARDS has the section {x} in {seen.count(x)} shards (each runs once)")
                if x not in t["SECTIONS"]:
                    problems.append(f"{f}: SHARDS names {x}, which is not in SECTIONS")
            for x in t["SECTIONS"]:
                if x not in seen:
                    problems.append(f"{f}: the section {x} is in no shard of SHARDS (GitHub's full run would skip it)")
        with open(os.path.join(HERE, f), encoding="utf8") as fh:
            used = set(re.findall(r"""TAGS\.unit\(["']([^"']+)["']\)|run_section\(["']([^"']+)["']\)""", fh.read()))
        used = {a or b for a, b in used} | set(t["PARTS"])          # check_server.py's parts are set by name from PARTS
        for u in sorted(set(t["CHECK_TAGS"]) - used):
            problems.append(f"{f}: the part {u} of CHECK_TAGS is never run")
        for u in sorted(used - set(t["CHECK_TAGS"])):
            problems.append(f"{f}: the part {u} is run but not in CHECK_TAGS (its checks would be untagged)")
    lines, said = tag_lines(), dict(re.findall(r"^### (\S+)\s*$(?:(?!^### ).)*?^\*\*Check tags:\*\* ([^\n]*)$", _map_text(), re.M | re.S))
    for name in mapped:
        if name.startswith(("FE-", "BE-", "DB-")) and lines[name].startswith("none"):
            problems.append(f"{name} has no check of its own in check_server.py or check_browser.py")
        if said.get(name) != lines[name]:
            problems.append(f"{name}'s \"**Check tags:**\" line in docs/BLOCKS.md should read: {lines[name]}")
    return problems


def page_block_problems(js, mapped):
    """One block per page (GP, 7 Dec 2026): in web/pages/blocks.js every page address (PAGES), Right cost's tabs (CALC_TABS)
    and the New cost popup's tabs (POPUP) name a block of the map, and no two of them name the same block. A page's own
    sub-addresses (forecast/sources, item/<a fabric>) are its address's, and the panels over a page (PANELS) may name the
    page's block, so neither is counted."""
    problems, seen = [], {}
    for table in ("PAGES", "CALC_TABS", "POPUP"):
        m = re.search(r"const " + table + r" = \{(.*?)\};", js, re.S)
        if not m:
            problems.append(f"web/pages/blocks.js has no {table}")
            continue
        for addr, name in re.findall(r'([\w-]+|"[^"]+")\s*:\s*"([^"]+)"', m.group(1)):
            addr = f"{table}.{addr.strip(chr(34))}"
            if name not in mapped:
                problems.append(f"web/pages/blocks.js: {addr} names {name}, which is no block of the map")
            if name in seen:
                problems.append(f"web/pages/blocks.js: {seen[name]} and {addr} both name {name} (one block per page)")
            seen.setdefault(name, addr)
    return problems


def tracked():
    """The files git keeps (as they are in the working tree: a file deleted and not yet committed is not counted)."""
    raw = subprocess.run(["git", "ls-files", "-z"], cwd=HERE, capture_output=True, check=True).stdout.decode("utf8")
    return sorted(p for p in raw.split("\0") if p and os.path.exists(os.path.join(HERE, p)))


def compile_problems(paths):
    """Every Python file of the repository compiles on the Python the app runs on (3.11: CI and Azure; a newer one reads
    f-strings 3.11 cannot, the CI run of e9c9ba9). Compiled here on this interpreter, and also on a 3.11 found as
    RIGHTPRICE_PY311 or python3.11 on the PATH when this one is newer."""
    import shutil
    import subprocess
    out = []
    for p in paths:
        try:
            with open(os.path.join(HERE, p), encoding="utf8") as f:
                compile(f.read(), p, "exec")
        except SyntaxError as e:
            out.append(f"{p} does not compile on Python {sys.version_info.major}.{sys.version_info.minor}: {e.msg} (line {e.lineno})")
    py311 = os.environ.get("RIGHTPRICE_PY311") or shutil.which("python3.11")
    if sys.version_info[:2] != (3, 11) and py311:
        code = ("import sys\nbad = []\nfor p in sys.argv[1:]:\n    try:\n        compile(open(p, encoding='utf8').read(), p, 'exec')\n"
                "    except SyntaxError as e:\n        bad.append(f'{p} does not compile on Python 3.11: {e.msg} (line {e.lineno})')\nprint('\\n'.join(bad))")
        r = subprocess.run([py311, "-c", code, *[os.path.join(HERE, p) for p in paths]], capture_output=True, text=True)
        out += [x.replace(HERE + os.sep, "") for x in r.stdout.splitlines() if x.strip()]
    return out


def main():
    with open(MAP, encoding="utf8") as f:
        mapped = blocks(f.read())
    files = set(tracked())
    problems, notes, owner = [], [], {}
    for name, entries in mapped.items():
        if name.startswith(("FE-", "BE-")) and not entries:
            problems.append(f"{name} owns no file")
        for path, coming in entries:
            hits = sorted(p for p in files if p.startswith(path)) if path.endswith("/") else ([path] if path in files else [])
            if not hits:
                if coming:
                    notes.append(f"{path} ({name}) is not here yet: it comes with the front-end split")
                else:
                    problems.append(f"{path} is listed in {name} but is not in the repository")
                continue
            if coming:
                notes.append(f"{path} ({name}) is here now: its mark {COMING} can go")
            for p in hits:
                owner.setdefault(p, []).append(name)
    for p in sorted(files):
        got = owner.get(p, [])
        if not got:
            problems.append(f"{p} is in no block: add it to the block that owns it in docs/BLOCKS.md")
        elif len(got) > 1:
            problems.append(f"{p} is in {len(got)} blocks ({', '.join(got)}): a file belongs to exactly one")
    # the names on the screens (web/pages/blocks.js) and in the table of pages are blocks of the map
    with open(MAP, encoding="utf8") as f:
        table = re.findall(r"^\|[^|\n]*\|[^|\n]*\|\s*((?:FE|BE|DB)-[A-Za-z-]+)\s*\|\s*$", f.read(), re.M)
    with open(os.path.join(HERE, "web", "pages", "blocks.js"), encoding="utf8") as f:
        shown_js = f.read()
    shown = re.findall(r"""["']((?:FE|BE|DB)-[A-Za-z-]+)["']""", shown_js)
    for n in sorted(set(table) | set(shown)):
        if n not in mapped:
            problems.append(f"{n} is named {'on the screens (web/pages/blocks.js)' if n in shown else 'in the table of pages'} but is no block of the map")
    if not table:
        problems.append("docs/BLOCKS.md has no table of pages and their blocks")
    problems += page_block_problems(shown_js, mapped)
    problems += tag_problems(mapped)
    problems += check_file_problems()
    problems += lock_problems()
    problems += self_check_problems()
    problems += compile_problems(sorted(p for p in files if p.endswith(".py")))
    # each block's history is its note, docs/blocks/<NAME>.md (since 1 Dec 2026, blocks step 3)
    notes_dir = os.path.join(HERE, "docs", "blocks")
    note_files = {f[:-3] for f in os.listdir(notes_dir) if f.endswith(".md")} if os.path.isdir(notes_dir) else set()
    for n in mapped:
        if n not in note_files:
            problems.append(f"{n} has no note: add docs/blocks/{n}.md (its history, newest first)")
    for n in sorted(note_files - set(mapped)):
        problems.append(f"docs/blocks/{n}.md is the note of no block of the map")
    counts = {n: sum(1 for p, b in owner.items() if n in b) for n in mapped}
    print(f"docs/BLOCKS.md: {len(mapped)} blocks, {len(files)} files")
    print("  " + ", ".join(f"{n} {c}" for n, c in counts.items()))
    for n in notes:
        print("  note: " + n)
    for p in problems:
        print("  MISMATCH " + p)
    print("ALL OK" if not problems else "SOMETHING FAILED")
    return 0 if not problems else 1


def cli(argv):
    if argv[:1] == ["--changed"]:
        for name, files in changed_with_checks(changed_files(argv[1:]))[0].items():
            print(name)
        return 0
    if argv[:1] == ["--plan"]:
        labels = [x for x in os.environ.get("RIGHTPRICE_LABELS", "").split(",") if x]
        p = plan(changed_files(argv[1:]), os.environ.get("RIGHTPRICE_EVENT", "pull_request"), labels)
        print(json.dumps(p, indent=1))
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                for k in ("mode", "why", "blocks"):
                    f.write(f"{k}={p[k]}\n")
                f.write(f"server={json.dumps(p['server'])}\nshards={json.dumps(p['shards'])}\nscreens={str(p['screens']).lower()}\n")
        return 0
    if argv == ["--lock"]:
        return make_lock()
    if argv[:1] == ["--tags"]:
        for name, line in tag_lines().items():
            print(f"{name}: {line}")
        return 0
    if argv:
        raise SystemExit("usage: python tools/blocks_check.py [--changed [FILE ...] | --plan [FILE ...] | --tags | --lock]")
    return main()


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
