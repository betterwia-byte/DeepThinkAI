"""A throw-away copy of a project without instruction files, heavy folders or credentials (used by the evaluation
harnesses to run sessions on a frozen copy of the code). Moved out of explore.py when DEEP left the plugin (09/12)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from typing import List, Optional

INSTRUCTION_FILES = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude", ".deepthinkai", ".git")
HEAVY_DIRS = ("__pycache__", "node_modules", ".venv", "venv", ".tox", ".mypy_cache", ".pytest_cache", ".next")


def _git_files(cwd: str) -> Optional[List[str]]:
    """What git sees as the project under cwd: tracked files and untracked ones not ignored. None outside git."""
    try:
        res = subprocess.run(["git", "-C", cwd, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode != 0:
        return None
    return sorted({p for p in res.stdout.decode("utf-8", "replace").split("\0") if p})


def _skipped(rel: str) -> bool:
    return any(part in INSTRUCTION_FILES or part in HEAVY_DIRS for part in rel.replace("\\", "/").split("/"))


def _walk_files(cwd: str) -> List[str]:
    out = []
    for dp, dn, fn in os.walk(cwd):
        dn[:] = [d for d in dn if d not in INSTRUCTION_FILES and d not in HEAVY_DIRS]
        out += [os.path.relpath(os.path.join(dp, f), cwd) for f in fn]
    return sorted(out)


# Credentials stay out of child copies (audit 07/12, security): the sessions would read them and their exchanges are
# archived. Templates (.env.example…) are kept; the omitted names (never the contents) are listed for the session.
_SECRET_NAME = re.compile(r"(?i)^(?:\.env(?:\..*)?|id_(?:rsa|dsa|ecdsa|ed25519)(?:\.pub)?|\.npmrc|\.pypirc|\.netrc|"
                          r"\.htpasswd|credentials(?:\.\w+)?|secrets?\.(?:json|ya?ml|toml|env|ini)|"
                          r"service[-_]account.*\.json|.*\.(?:pem|key|p12|pfx|jks|keystore))$")
_SECRET_TEMPLATE = re.compile(r"(?i)\.(?:example|sample|template|dist)$")
OMITTED_NOTE = ".deepthinkai-omitted.txt"


def _secret(rel: str) -> bool:
    name = os.path.basename(rel)
    return bool(_SECRET_NAME.match(name)) and not _SECRET_TEMPLATE.search(name)


def _project_copy(cwd: str) -> str:
    """A throw-away copy the child session works in. In a git repository: only what git sees as the project (a real
    1.3 GB repository of ignored clones took 27-30 s per copy); never instruction files, .git, heavy folders or
    credential files. Links are copied as content (a write through a link would reach the original); broken links
    are skipped."""
    dst = os.path.join(tempfile.mkdtemp(prefix="dt-explore-"), "projet")
    os.makedirs(dst)
    files = _git_files(cwd)
    omitted = []
    for rel in files if files is not None else _walk_files(cwd):
        src = os.path.join(cwd, rel)
        if _skipped(rel) or not os.path.lexists(src) or os.path.isdir(src):
            continue
        if _secret(rel):
            omitted.append(rel)
            continue
        os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
        try:
            shutil.copy2(src, os.path.join(dst, rel))
        except OSError:  # broken link or unreadable file: the session will not see it
            continue
    if omitted:
        with open(os.path.join(dst, OMITTED_NOTE), "w", encoding="utf-8") as f:
            f.write("Fichiers présents dans le projet mais non copiés (identifiants ou secrets ; contenu non transmis) :\n"
                    + "\n".join(omitted) + "\n")
    return dst
