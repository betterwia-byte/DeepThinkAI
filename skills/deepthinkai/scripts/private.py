"""The .deepthinkai/ folder holds the person's messages and the archived model exchanges: it ignores itself for git,
whoever writes into it first (audit 07/12, Sonnet security: only the analysis runs created the .gitignore; the
re-evaluation and interpretation archives, the graph, the interaction notes and the mode file did not)."""
import os

FOLDER = ".deepthinkai"


def ensure_ignored(path: str) -> None:
    """path: a file or folder inside some .deepthinkai/ folder (other paths are left alone)."""
    parts = os.path.abspath(path).split(os.sep)
    if FOLDER not in parts:
        return
    root = os.sep.join(parts[:parts.index(FOLDER) + 1]) or os.sep
    os.makedirs(root, exist_ok=True)
    ignore = os.path.join(root, ".gitignore")
    if not os.path.exists(ignore):
        with open(ignore, "w", encoding="utf-8") as f:
            f.write("*\n")


def write_json(path: str, data, **dump_options) -> None:
    """Write JSON atomically: a reader, another session or an interruption never sees a half-written file (a failed
    write leaves the previous content)."""
    import json
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    ensure_ignored(path)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, **dump_options)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
