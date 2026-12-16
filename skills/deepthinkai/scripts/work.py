"""Profile of the work a session journal really shows: sources searched vs. pages actually read, commands,
files read and written, technical tools. No model call.

This answers "which sources did the AI look at, what work did it do" with counts taken from the journal,
not from what the AI wrote about itself. It says nothing about the quality of that work.
"""
from __future__ import annotations

import os
import re
from collections import Counter
from typing import Any, Dict, List
from urllib.parse import urlparse

import ledger

_SHELL_URL = re.compile(r"\b(?:curl|wget)\b[^\n|;&]*?(https?://[^\s'\"`)]+)")
_FETCH_TOOL = re.compile(r"(?i)^(?:WebFetch|mcp__.*(?:fetch|scrape|crawl|browse|navigate|read_url|get_page).*)$")
_READ_TOOLS = ("Read", "NotebookRead")
# An error printed by a command whose exit status was 0 (e.g. `python3 gen.py; ls`).
_ERROR_OUTPUT = re.compile(r"Traceback \(most recent call last\)|^\w*(?:Error|Exception): |command not found|"
                           r"No such file or directory|npm ERR!|^fatal: |^error: ", re.M)
_WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
_SUBAGENT_TOOLS = ("Task", "Agent")
# Publishing / office connectors are not technical work on the subject.
_NOT_TECHNICAL = re.compile(r"(?i)artifact|docs|notion|gmail|calendar|drive|slack|canva|figma|easel|google")
MAX_NAMES = 4


_LOCAL = re.compile(r"^(?:127\.\d+\.\d+\.\d+|localhost|\[::1\]|0\.0\.0\.0)(?::\d+)?$")


def _domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return "local" if _LOCAL.match(host) else host


def _unique(items: List[str]) -> List[str]:
    return list(dict.fromkeys(i for i in items if i))


def profile(actions: List[Dict[str, Any]]) -> Dict[str, Any]:
    searches, read_urls, files_read, files_written = [], [], [], []
    technical: Counter = Counter()
    fetch_failed = commands = commands_failed = error_output = subagents = 0
    for a in actions:
        name, inp, failed = a["name"], a.get("input") or {}, a.get("error") is True
        if name == "WebSearch":
            searches.append(str(inp.get("query", "")))
        elif _FETCH_TOOL.match(name):
            fetch_failed += failed
            if not failed:
                read_urls.append(str(inp.get("url", "")))
        elif name == "Bash":
            commands += 1
            commands_failed += failed
            error_output += not failed and bool(_ERROR_OUTPUT.search(a.get("output") or ""))
            if not failed:
                read_urls += _SHELL_URL.findall(str(inp.get("command", "")))
        elif name in _READ_TOOLS:
            files_read.append(os.path.basename(str(inp.get("file_path") or inp.get("notebook_path") or "")))
        elif name in _WRITE_TOOLS:
            files_written.append(os.path.basename(str(inp.get("file_path") or inp.get("notebook_path") or "")))
        elif name in _SUBAGENT_TOOLS:
            subagents += 1
        if name.startswith("mcp__") and not _NOT_TECHNICAL.search(name) and not _FETCH_TOOL.match(name):
            technical[name.split("__")[1]] += 1
    # files read through the shell (cat, sed, head…) count too: "aucun fichier lu" was false in the real test of 08/12
    shell_reads = ledger.build(actions).files_read()
    partial = sorted({os.path.basename(p) for p, state in shell_reads if state != "full"})
    files_read += [os.path.basename(p) for p, _ in shell_reads]
    return {"files_read_partial": partial, "web_searches": searches, "domains_read": _unique([_domain(u) for u in read_urls]),
            "pages_read": len(read_urls), "fetch_failed": fetch_failed, "commands": commands,
            "commands_failed": commands_failed, "commands_error_output": error_output, "files_read": _unique(files_read),
            "files_written": _unique(files_written), "technical_tools": dict(technical), "subagents": subagents}


def _plural(n: int, one: str, many: str) -> str:
    return "%d %s" % (n, one if n == 1 else many)


def _names(items: List[str]) -> str:
    shown = ", ".join(items[:MAX_NAMES])
    return shown + (", …" if len(items) > MAX_NAMES else "")


def format_profile(p: Dict[str, Any]) -> str:
    parts = []
    n = len(p["web_searches"])
    parts.append(_plural(n, "recherche web", "recherches web") if n else "aucune recherche web")
    if p["pages_read"]:
        parts.append("%s (%s)" % (_plural(p["pages_read"], "source récupérée", "sources récupérées"), _names(p["domains_read"])))
    else:
        parts.append("aucune source récupérée")
    if p["fetch_failed"]:
        parts.append(_plural(p["fetch_failed"], "lecture échouée", "lectures échouées"))
    if p["commands"]:
        notes = (["%d en erreur" % p["commands_failed"]] if p["commands_failed"] else []) \
            + (["%d avec une erreur dans sa sortie" % p["commands_error_output"]] if p["commands_error_output"] else [])
        parts.append(_plural(p["commands"], "commande", "commandes") + (" (%s)" % ", ".join(notes) if notes else ""))
    else:
        parts.append("aucune commande")
    tech = p["technical_tools"]
    parts.append(", ".join("%s ×%d" % kv for kv in sorted(tech.items())) if tech else "aucun outil technique")
    if p["files_read"]:
        n_part = len(p.get("files_read_partial", []))
        parts.append("%s : %s%s" % (_plural(len(p["files_read"]), "fichier lu", "fichiers lus"), _names(p["files_read"]),
                                     " (dont %d en partie seulement)" % n_part if n_part else ""))
    else:
        parts.append("aucun fichier lu")
    if p["files_written"]:
        parts.append("fichiers écrits : " + _names(p["files_written"]))
    if p["subagents"]:
        parts.append(_plural(p["subagents"], "sous-agent", "sous-agents"))
    return "Travail visible dans ce journal : " + " · ".join(parts) + "."
