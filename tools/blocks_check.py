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
    python tools/blocks_check.py --tags                 each block's "Check tags" line, as the tables give it"""
import ast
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
FULL_BLOCKS = ("CHECKS", "DEPLOY", "DATA", "TOOLS")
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


def tables(name):
    """A check file's CHECK_TAGS (part: its blocks), CHECK_NEEDS (part: the parts it needs) and SECTIONS (check_browser:
    part: seconds), read from the file without running it."""
    with open(os.path.join(HERE, name), encoding="utf8") as f:
        tree = ast.parse(f.read())
    out = {"CHECK_TAGS": {}, "CHECK_NEEDS": {}, "SECTIONS": {}, "PARTS": (), "SHARDS": ()}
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


def plan(files, event="pull_request", labels=()):
    """What GitHub's checks run for a change: {"mode": "full" | "blocks", "why", "blocks", "server": [job, ...],
    "shards": ["i/n", ...], "screens", "parts": {file: [parts run]}}."""
    by = changed_blocks(files)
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
    full_server = [{"parts": "suite", "engine": True}, {"parts": "assistant"}, {"parts": "access,move,layer"}]
    if why:         # every browser section, in check_browser.py's fixed shards (six since 4 Dec 2026)
        n = len(tables("check_browser.py")["SHARDS"]) or 3
        return {"mode": "full", "why": why, "blocks": "", "changed": names, "server": full_server,
                "shards": [f"{i}/{n}" for i in range(1, n + 1)], "screens": False, "parts": {}}
    chosen = {n for n in names if n != "DOCS"} or {SMOKE}
    s, b = tables("check_server.py"), tables("check_browser.py")
    srv = run_parts(s["CHECK_TAGS"], s["CHECK_NEEDS"], chosen)
    brw = run_parts(b["CHECK_TAGS"], b["CHECK_NEEDS"], chosen)
    parts = [p for p in ("access", "assistant") if p in srv]          # the suite runs always: the smoke test is in it
    server = [{"parts": "suite", "engine": True}] + ([{"parts": ",".join(parts)}] if parts else [])
    secs = [x for x in b["SECTIONS"] if x in brw]
    weight = sum(b["SECTIONS"][x] for x in secs)
    n = max(1, min(3, len(secs), -(-weight // 240)))
    return {"mode": "blocks", "why": f"only {', '.join(names)} changed", "blocks": ",".join(sorted(chosen)), "changed": names,
            "server": server, "shards": [f"{i}/{n}" for i in range(1, n + 1)], "screens": any(x.startswith("FE-") for x in chosen),
            "parts": {"check_server.py": sorted(p for p in srv if p in s["CHECK_TAGS"]), "check_browser.py": secs}}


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
        shown = re.findall(r"""["']((?:FE|BE|DB)-[A-Za-z-]+)["']""", f.read())
    for n in sorted(set(table) | set(shown)):
        if n not in mapped:
            problems.append(f"{n} is named {'on the screens (web/pages/blocks.js)' if n in shown else 'in the table of pages'} but is no block of the map")
    if not table:
        problems.append("docs/BLOCKS.md has no table of pages and their blocks")
    problems += tag_problems(mapped)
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
        for name, files in changed_blocks(changed_files(argv[1:])).items():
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
    if argv[:1] == ["--tags"]:
        for name, line in tag_lines().items():
            print(f"{name}: {line}")
        return 0
    if argv:
        raise SystemExit("usage: python tools/blocks_check.py [--changed [FILE ...] | --plan [FILE ...] | --tags]")
    return main()


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
