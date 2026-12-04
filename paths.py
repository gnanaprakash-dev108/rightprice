"""Where the source workbooks live.

Order of preference (read from the environment at each look, so a file copied in is found with no restart):
  1. the folder `inputs` inside the server's data folder (RIGHTPRICE_DATA; on Azure /home/rightprice-data/inputs, which
     survives redeploys): where a server keeps a real file the repository does not carry. First even when
     SHOULD_COST_INPUTS is set, so a server's real file always wins over any copy that came with the code
  2. the folder named in the environment variable SHOULD_COST_INPUTS
  3. an 'inputs' folder inside this project (the layout used in the repository; its files are made up)
  4. the folder above this project (the original desktop layout)
The app itself needs none of them: it runs from data/Rate_Master.xlsx alone.

The data files the repository carries are made up (tools/make_up_masters.py; GP, 4 Dec 2026, "Repo clean-up"), and carry
MADE_UP_MARK in their properties. made_up(path) says whether a file is one of them; an action that would write a made-up
file's figures into a database refuses unless RIGHTPRICE_MADE_UP_DATA=allow (the checks set it), so a server never takes
made-up market prices for real ones.
"""
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
_local = os.path.join(HERE, "inputs")
INPUT_DIR = os.environ.get("SHOULD_COST_INPUTS") or (_local if os.path.isdir(_local) else os.path.dirname(HERE))
MADE_UP_MARK = "RightPrice made-up data"


def _folders():
    data = os.environ.get("RIGHTPRICE_DATA")
    named = os.environ.get("SHOULD_COST_INPUTS")
    first = ([os.path.join(data, "inputs")] if data else []) + ([named] if named else [])
    return first + [INPUT_DIR, os.path.dirname(HERE)]


def find(name):
    """Full path of an input file, looking in the folders above in order."""
    for folder in _folders():
        p = os.path.join(folder, name)
        if os.path.exists(p):
            return p
    return os.path.join(INPUT_DIR, name)


def made_up(path):
    """Whether a workbook is one of the made-up data files (its properties carry MADE_UP_MARK). False for any other file,
    or one that cannot be read. The answer is kept per path, size and modification time, so a page asking again does not
    open the file again; a file replaced on disk is looked at afresh."""
    try:
        st = os.stat(path)
    except OSError:
        return False
    key = (os.path.abspath(path), st.st_size, st.st_mtime_ns)
    if key not in _made_up_seen:
        try:
            with zipfile.ZipFile(path) as z:
                core = z.read("docProps/core.xml").decode("utf8", "replace")
            _made_up_seen[key] = bool(re.search(r"<cp:keywords>[^<]*" + re.escape(MADE_UP_MARK), core))
        except (OSError, KeyError, zipfile.BadZipFile):
            _made_up_seen[key] = False
    return _made_up_seen[key]


_made_up_seen = {}


def made_up_allowed():
    """Whether made-up data may be written into the database in use: only where RIGHTPRICE_MADE_UP_DATA=allow (the checks)."""
    return os.environ.get("RIGHTPRICE_MADE_UP_DATA", "").strip().lower() == "allow"


def made_up_refusal(path):
    """The words for refusing to write a made-up file's figures into a database, or None when it may be used."""
    if not made_up(path) or made_up_allowed():
        return None
    return (f"The file {os.path.basename(path)} on this server is the made-up copy the code carries, not real market prices, so "
            "nothing was loaded. Put the real file in the server's data folder under inputs/ (for example "
            f"/home/rightprice-data/inputs/{os.path.basename(path)}) and try again.")
