"""What the documentation says versus what the repository contains. No model call; only facts a program can check.

  - a path the README/docs point to (link or inline code) that does not exist;
  - `npm run X` / `pnpm X` / `yarn X` documented while package.json has no script X; `make X` without target X;
  - `python foo.py` / `bash foo.sh` / `./foo.sh` documented while the file does not exist;
  - environment variables the code reads that the example file (.env.example…) never mentions, when there is one.

Research (09/12): doc-code inconsistency detectors built on language models flag most functions (DocPrism reports
precision 0.47-0.67); this keeps to what can be checked exactly. Placeholders (<x>, {x}, $X, …) are ignored.
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, Iterator, List, Set

_HISTORY = re.compile(r"(?i)^(?:changelog|changes|history|release|news|agents|claude|gemini|copilot|handoff|todo|"
                      r"retrospective|audit|security|contributing|code_of_conduct)")
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "site-packages", ".tox"}
MAX_DOCS = 40
MAX_CODE_FILES = 800
_LINK = re.compile(r"\]\(\s*<?([^)\s>#?]+)")
_CODE_SPAN = re.compile(r"`([^`\n]{2,120})`")
_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.S)
_PATHLIKE = re.compile(r"^(?:\./)?(?:[\w.@-]+/)+[\w.@-]+\.[A-Za-z0-9]{1,6}$")
_PLACEHOLDER = re.compile(r"(?:^|/)_?generated/|(?:^|/)(?:dist|build|out)/|[<>{}$*|]|\.\.\.|…|\bpath/to\b|\bmy[-_]|your[-_]|example\b|foo|bar\b|xxx", re.I)
_LEAD = r"(?:^\s*(?:\$\s+)?|&&\s*|;\s*)"  # a command starts its line (after an optional "$ ") or follows && / ;
_SCRIPT_CMD = re.compile(_LEAD + r"(?:npm[ \t]+run|pnpm(?:[ \t]+run)?|yarn(?:[ \t]+run)?|bun[ \t]+run)[ \t]+([\w:-]+)(?![\w./])")
_MAKE_CMD = re.compile(_LEAD + r"make[ \t]+([\w.-]+)(?=\s|$)")
_FILE_CMD = re.compile(_LEAD + r"(?:[A-Z_]+=\S+\s+)*(?:python3?|bash|sh|node|ruby|perl|uv\s+run|poetry\s+run\s+python)\s+((?:\./)?[\w./-]+\.(?:py|sh|js|mjs|ts|rb|pl))\b"
                       r"|" + _LEAD + r"(\./[\w./-]+\.(?:sh|py))\b")
_ENV_READ = re.compile(r"os\.environ\.get\(\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]|os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]|"
                       r"os\.environ\[\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]\s*\]|process\.env\.([A-Z][A-Z0-9_]{2,})|"
                       r"process\.env\[\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]\s*\]|import\.meta\.env\.([A-Z][A-Z0-9_]{2,})")
_ENV_EXAMPLES = (".env.example", ".env.sample", ".env.template", ".env.dist", "env.example", ".env.local.example")
_STANDARD_ENV = {"HOME", "PATH", "USER", "SHELL", "PWD", "TMPDIR", "TEMP", "TMP", "LANG", "TERM", "CI", "DEBUG", "NODE_ENV",
                 "PYTHONPATH", "VIRTUAL_ENV", "GITHUB_ACTIONS", "GITHUB_TOKEN", "PORT", "HOSTNAME", "LOG_LEVEL", "TZ",
                 "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "EDITOR", "COLUMNS", "NO_COLOR", "FORCE_COLOR"}


def _docs(root: str) -> List[str]:
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP_DIRS and not d.startswith("."))
        depth = os.path.relpath(dp, root).count(os.sep)
        for f in sorted(fn):
            if f.lower().endswith((".md", ".rst")) and not _HISTORY.search(f) and \
                    (depth == 0 or f.lower().startswith("readme") or "doc" in dp.lower()):
                out.append(os.path.join(dp, f))
        if len(out) >= MAX_DOCS:
            break
    return out[:MAX_DOCS]


def _read(path: str, limit: int = 300_000) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def _exists(root: str, doc_dir: str, rel: str) -> bool:
    rel = rel.split("#")[0].split("?")[0]
    cands = [os.path.normpath(os.path.join(doc_dir, rel)), os.path.normpath(os.path.join(root, rel.lstrip("/")))]
    return any(os.path.exists(c) for c in cands)


def _commands(text: str) -> Iterator[str]:
    """Lines of fenced shell blocks only: inline code is often prose ("`make migrate` does not exist on purpose")."""
    for m in _FENCE.finditer(text):
        lang = text[m.start() + 3:text.find("\n", m.start())].strip().lower()  # the fence's own language only
        if lang in ("python", "py", "json", "jsonc", "yaml", "yml", "toml", "js", "ts", "javascript", "typescript", "text",
                    "txt", "diff", "ini", "html", "css", "sql", "xml"):
            continue
        for line in m.group(1).splitlines():
            if re.search(r"(?:^|[\s;&(])(?:cd|pushd)\s", line):
                break  # the rest of the block runs in another folder
            yield line


def _scripts(root: str) -> Set[str]:
    try:
        return set((json.loads(_read(os.path.join(root, "package.json"))) or {}).get("scripts") or {})
    except (ValueError, AttributeError):
        return set()


def _all_targets_and_scripts(root: str) -> Set[str]:
    out: Set[str] = set()
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in _SKIP_DIRS and not d.startswith(".")]
        if "package.json" in fn:
            out |= _scripts(dp)
        if {"Makefile", "makefile", "GNUmakefile"} & set(fn):
            out |= _make_targets(dp)
        n += 1
        if n > 2000:
            out.add("__any__")
            break
    return out


def _make_targets(root: str) -> Set[str]:
    try:
        present = set(os.listdir(root))
    except OSError:
        return set()
    mk = next((n for n in ("GNUmakefile", "makefile", "Makefile") if n in present), "")
    text = _read(os.path.join(root, mk)) if mk else ""
    return set(re.findall(r"^([\w.-]+)\s*:(?!=)", text, re.M)) | ({"__any__"} if re.search(r"^%\s*:", text, re.M) else set())


def _env_documented(root: str, docs_text: str) -> Set[str]:
    names = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", docs_text))
    for n in _ENV_EXAMPLES:
        names |= set(re.findall(r"^\s*(?:export\s+)?#?\s*([A-Z][A-Z0-9_]{2,})\s*=", _read(os.path.join(root, n)), re.M))
    return names


def _env_read(root: str, budget_end: float) -> Dict[str, str]:
    """Variable -> first file that reads it (Python, JS/TS)."""
    found: Dict[str, str] = {}
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP_DIRS and not d.startswith(".") and d not in ("tests", "test", "__tests__"))
        for f in sorted(fn):
            if not f.endswith((".py", ".js", ".mjs", ".cjs", ".ts", ".tsx")) or re.search(r"(?:^test_|\.test\.|\.spec\.)", f):
                continue
            n += 1
            if n > MAX_CODE_FILES or time.time() > budget_end:
                return found
            path = os.path.join(dp, f)
            for m in _ENV_READ.finditer(_read(path, 200_000)):
                name = next(g for g in m.groups() if g)
                found.setdefault(name, os.path.relpath(path, root))
    return found


def _anywhere(root: str, name: str, limit: int = 3000) -> bool:
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in _SKIP_DIRS and not d.startswith(".")]
        if name in fn or name in dn:
            return True
        n += len(fn)
        if n > limit:
            return True  # too big to tell: assume it exists elsewhere rather than raise a false alarm
    return False


def scan(root: str, budget_s: float = 2.0) -> List[Dict[str, Any]]:
    t_end = time.time() + budget_s
    found: List[Dict[str, Any]] = []
    scripts, targets = _scripts(root), _make_targets(root)
    has_pkg = os.path.isfile(os.path.join(root, "package.json"))
    everywhere = _all_targets_and_scripts(root)
    docs = _docs(root)
    all_docs = ""
    for doc in docs:
        if time.time() > t_end:
            break
        text = _read(doc)
        all_docs += text
        rel_doc, ddir = os.path.relpath(doc, root), os.path.dirname(doc)
        seen: Set[str] = set()
        for m in _LINK.finditer(text):
            target = m.group(1)
            if re.match(r"^(?:[a-z]+:|//|#|mailto:)", target, re.I) or _PLACEHOLDER.search(target) or target in seen:
                continue
            seen.add(target)
            if not _exists(root, ddir, target) and not target.startswith("/") and not _anywhere(root, os.path.basename(target.rstrip("/"))):
                found.append({"kind": "missing_path", "doc": rel_doc, "what": target})
        own_scripts, own_targets = (_scripts(ddir), _make_targets(ddir)) if ddir != root else (scripts, targets)
        for line in _commands(text):
            if (_PLACEHOLDER.search(line) and not _SCRIPT_CMD.search(line)) or re.search(r"(?:^|[\s;&(])cd\s|--prefix|-C\s", line):
                continue  # run from another folder: what it names cannot be checked from here
            for m in _SCRIPT_CMD.finditer(line):
                name = m.group(1)
                if (has_pkg or own_scripts) and name not in scripts | own_scripts | everywhere and "__any__" not in everywhere and name not in ("install", "add", "dlx", "create", "exec", "test",
                                                                     "start", "x", "init", "global", "i", "ci") \
                        and not name.startswith("-"):
                    found.append({"kind": "missing_script", "doc": rel_doc, "what": "npm run " + name})
            for m in _MAKE_CMD.finditer(line):
                name = m.group(1)
                known = targets | own_targets
                if known and "__any__" not in known | everywhere and name not in known | everywhere and not name.startswith("-"):
                    found.append({"kind": "missing_target", "doc": rel_doc, "what": "make " + name})
            for m in _FILE_CMD.finditer(line):
                f = m.group(1) or m.group(2)
                if f and not _PLACEHOLDER.search(f) and not _exists(root, ddir, f) and not _anywhere(root, os.path.basename(f)):
                    found.append({"kind": "missing_file", "doc": rel_doc, "what": line.strip()[:80]})
    if any(os.path.isfile(os.path.join(root, n)) for n in _ENV_EXAMPLES):
        documented = _env_documented(root, "")  # the example file is the reference; a README mention is not enough
        missing = [(n, w) for n, w in sorted(_env_read(root, t_end).items()) if n not in documented and n not in _STANDARD_ENV]
        if missing:
            found.append({"kind": "undocumented_env", "doc": "%d variable(s)" % len(missing),
                          "what": ", ".join("%s (%s)" % (n, w) for n, w in missing[:4]) + (", …" if len(missing) > 4 else "")})
    return _dedup(found)


def _dedup(found: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out, seen = [], set()
    for f in found:
        key = (f["kind"], f["what"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


_WORDS = {"missing_path": "chemin cité mais absent du dépôt", "missing_script": "commande documentée, script absent de package.json",
          "missing_target": "commande documentée, cible absente du Makefile", "missing_file": "commande documentée, fichier absent",
          "undocumented_env": "variable d'environnement lue par le code, absente de l'exemple de configuration"}


def describe(f: Dict[str, Any]) -> str:
    return "%s : %s — « %s »" % (f["doc"], _WORDS[f["kind"]], f["what"])
