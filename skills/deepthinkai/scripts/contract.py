"""Evidence contract: what the work should leave in the journal, written *before* the work, checked after it.
No model call for the check.

A contract is JSON: {"request": "...", "expected": [{"id", "what", "kind", ...}, ...]} with kind:
  tool     "any_of": [names]   one of these tools was really run (not only downloaded or mentioned)
  command  "pattern": regex    a shell command matching it ran without error
  output   "pattern": regex    some tool output contains it (e.g. decompiled code)
  source   "pattern": regex    a page or file was fetched from a matching URL
  file     "pattern": regex    a file matching it was written or edited
An expected piece of evidence that is missing is a *possible omission*, not proof the work was not done
elsewhere; one that is present proves neither success nor correctness.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

import claims
import deepthinkai
import work

KINDS = ("tool", "command", "output", "source", "file")
_WRITES = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def _validate(contract: Dict[str, Any]) -> List[Dict[str, Any]]:
    items = contract.get("expected") if isinstance(contract, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError("contract: 'expected' must be a non-empty list")
    for it in items:
        if it.get("kind") not in KINDS:
            raise ValueError("contract %s: kind must be one of %s" % (it.get("id"), ", ".join(KINDS)))
        if it["kind"] == "tool":
            if not it.get("any_of"):
                raise ValueError("contract %s: 'any_of' is required for kind tool" % it.get("id"))
            continue
        try:
            re.compile(it.get("pattern") or "")
        except re.error as exc:
            raise ValueError("contract %s: invalid regex: %s" % (it.get("id"), exc)) from exc
        if not it.get("pattern"):
            raise ValueError("contract %s: 'pattern' is required" % it.get("id"))
    return items


def _matches(rx: "re.Pattern[str]", pairs: List[tuple]) -> Dict[str, Any]:
    hits = [(text, failed) for text, failed in pairs if rx.search(text)]
    if not hits:
        return {"status": "missing", "evidence": ""}
    ok = [t for t, failed in hits if not failed]
    return {"status": "met" if ok else "failed",
            "evidence": "%d trace(s)%s, ex. %s" % (len(hits), "" if ok else ", toutes en erreur", (ok or [hits[0][0]])[0][:100])}


def _check_item(it: Dict[str, Any], acts: List[Dict[str, Any]]) -> Dict[str, Any]:
    if it["kind"] == "tool":
        verdicts = [(name,) + claims.tool_verdict(name, acts) for name in it["any_of"]]
        for wanted in ("used", "used_failed", "setup_only"):
            for name, verdict, detail in verdicts:
                if verdict == wanted:
                    status = {"used": "met", "used_failed": "failed", "setup_only": "missing"}[wanted]
                    return {"status": status, "evidence": "%s : %s" % (name, detail)}
        return {"status": "missing", "evidence": ""}
    rx = re.compile(it["pattern"], re.I | re.M)
    if it["kind"] == "command":
        pairs = [(c, a["error"] is True) for a in acts if a["name"] == "Bash" for c in [str(a["input"].get("command", ""))]]
    elif it["kind"] == "output":
        pairs = [(a["output"], a["error"] is True) for a in acts if a["output"]]
    elif it["kind"] == "source":
        p = work.profile([a for a in acts if a["error"] is not True])
        urls = [str(a["input"].get("url", "")) for a in acts if a["name"] == "WebFetch" and a["error"] is not True]
        urls += [u for a in acts if a["name"] == "Bash" and a["error"] is not True
                 for u in work._SHELL_URL.findall(str(a["input"].get("command", "")))]
        pairs = [(u, False) for u in urls] + [(d, False) for d in p["domains_read"]]
    else:
        files = [str(a["input"].get("file_path") or a["input"].get("notebook_path") or "") for a in acts if a["name"] in _WRITES]
        files += [t for a in acts if a["name"] == "Bash" for t in deepthinkai.shell_write_targets(str(a["input"].get("command", "")))]
        pairs = [(f, False) for f in files if f]
    return _matches(rx, pairs)


def check(contract: Dict[str, Any], acts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{"id": it.get("id", "?"), "what": it.get("what", ""), "kind": it["kind"], **_check_item(it, acts)}
            for it in _validate(contract)]


def format_contract(results: List[Dict[str, Any]]) -> str:
    met = sum(r["status"] == "met" for r in results)
    lines = ["CONTRAT DE PREUVES — %d/%d preuves attendues visibles dans ce journal :" % (met, len(results))]
    mark = {"met": "✓", "failed": "⚠", "missing": "✗"}
    label = {"met": "présent", "failed": "tenté, toujours en erreur", "missing": "absent de ce journal (omission possible)"}
    for r in results:
        line = "  %s %s %s : %s" % (mark[r["status"]], r["id"], r["what"], label[r["status"]])
        lines.append(line + (" — " + r["evidence"] if r["evidence"] else ""))
    lines.append("  (Présent ≠ réussi ni juste ; absent de ce journal ≠ jamais fait.)")
    return "\n".join(lines)
