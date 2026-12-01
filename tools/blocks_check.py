"""Checks that docs/BLOCKS.md, the map of RightPrice's named blocks, still fits the repository: every file git keeps is
listed in exactly one block, every file listed is there, and every block has its note (docs/blocks/<NAME>.md, its
history) and every note is a block's. Run: python tools/blocks_check.py   It must print ALL OK.

How the map is read: a block is a heading "### <NAME>" (FE-..., BE-..., DB-..., or TOOLS, CHECKS, DEPLOY, DOCS, DATA); its
files are the list after its "**Files:**" line, one "- `path`" a line (anything after the closing ` is a note). A path
ending in "/" stands for every file under that folder. A file marked "*(with the split)*" is one the front-end split
brings (web/rightcost.js split into web/shell-base.js and web/pages/rightcost-*.js): until that branch is merged it may be
missing, and once it is there the mark should go (said, not failed). The page labels' table is checked in a browser by
check_browser.py (section "blocks"), against web/pages/blocks.js."""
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


def tracked():
    """The files git keeps (as they are in the working tree: a file deleted and not yet committed is not counted)."""
    raw = subprocess.run(["git", "ls-files", "-z"], cwd=HERE, capture_output=True, check=True).stdout.decode("utf8")
    return sorted(p for p in raw.split("\0") if p and os.path.exists(os.path.join(HERE, p)))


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


if __name__ == "__main__":
    sys.exit(main())
