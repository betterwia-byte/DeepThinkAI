"""What part of a repository that arrived in the session (clone, download, extraction) was never opened. No model call.

Shown to the person at the end of a turn, once per repository and session: the top-level parts of the repository
of which not one file was read, listed or searched, with their size. It does not judge whether they mattered; it
makes the unexplored part visible ("explorer au-delà", 09/12), so that a verdict on "the repository" can be weighed.
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Tuple

import ledger

_SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".tox", ".mypy_cache"}
MIN_FILES = 2  # a part with a single file is not worth a line
MAX_PARTS = 6


def _parts(root: str, limit: int = 5000) -> Dict[str, List[str]]:
    """Top-level part of the repository -> its files (absolute paths)."""
    out: Dict[str, List[str]] = {}
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP)
        rel = os.path.relpath(dp, root)
        top = "." if rel == "." else rel.split(os.sep)[0] + "/"
        for f in fn:
            out.setdefault(top if top != "." else "(racine)", []).append(os.path.join(dp, f))
            n += 1
        if n > limit:
            break
    return out


def _touched(led: ledger.Ledger, path: str, searched_dirs: List[str]) -> bool:
    if led.read_state(path) != "none":
        return True
    return any(path == d or path.startswith(d.rstrip("/") + "/") for d in searched_dirs)


def unexplored(actions: List[Dict[str, Any]]) -> List[Tuple[str, int, int, List[Tuple[str, int]]]]:
    """(repository, files touched, files in all, [(part never touched, its file count)])."""
    led = ledger.build(actions)
    roots = [r for r in sorted(led.third_party) if os.path.isdir(r)]
    # a search (grep -r, Grep, find, ls) of a folder touches what is under it, but not its whole parent
    searched = [e["path"] for e in led.events if e["kind"] == "search" and e.get("path") and os.path.isdir(e["path"])]
    listed = [str(a.get("input", {}).get("command", "")) for a in actions if a.get("name") == "Bash"]
    out = []
    for root in roots:
        parts = _parts(root)
        total = sum(len(v) for v in parts.values())
        touched = 0
        never: List[Tuple[str, int]] = []
        for part, files in sorted(parts.items(), key=lambda kv: -len(kv[1])):
            hit = sum(1 for f in files if _touched(led, f, [d for d in searched if d != root]))
            touched += hit
            mentioned = part != "(racine)" and any(part.rstrip("/") in c for c in listed)
            if not hit and not mentioned and len(files) >= MIN_FILES:
                never.append((part, len(files)))
        if never:
            out.append((root, touched, total, never[:MAX_PARTS]))
    return out


def format_unexplored(items: List[Tuple[str, int, int, List[Tuple[str, int]]]]) -> str:
    if not items:
        return ""
    lines = ["DeepThinkAI — parties jamais ouvertes pendant cette session (aucun fichier lu, listé ou cherché) :"]
    for root, touched, total, never in items:
        lines.append("- %s (%d fichiers sur %d touchés) : %s" % (
            os.path.basename(root), touched, total, ", ".join("%s (%d fichiers)" % p for p in never)))
    return "\n".join(lines)
