#!/usr/bin/env python3
"""Look at the data files of a folder (JSON, JSONL, CSV) the way a careful reviewer would, by program. No model call.

Real test 08/12: the session without DeepThinkAI found that 101 of 104 quiz answers are the second option; the session
with it did not. The protocol only told Claude to read; this computes, for every record collection, how each short
field is distributed, and reports the fields where one value dominates (what an answer key, a label or a category
should not do), and identifiers referenced but never defined when a near-identical one exists ("rest-apis" for
"rest-api"). Findings are facts to examine, not conclusions: a dominant value can be legitimate.

Usage: python3 datascan.py FOLDER   (bounded: 200 files, 5 MB each, 2 s)
"""
from __future__ import annotations

import csv
import difflib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from typing import Any, Dict, Iterator, List, Tuple

MAX_FILES = 200
MAX_BYTES = 5_000_000
BUDGET_S = 2.0
MIN_RECORDS = 20
MAX_DISTINCT = 12
DOMINANT_SHARE = 0.85
MAX_FINDINGS = 6
# fields that describe the structure of an event log, not the data (07/12 journals: "subtype" = thinking_tokens)
_STRUCTURAL = {"type", "subtype", "kind", "event", "event_type", "level", "status", "role", "object", "version",
               "schema", "format", "encoding", "lang", "language", "source", "is_error", "isSidechain", "userType"}
_SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}


def _files(root: str) -> Iterator[str]:
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP and not d.startswith("."))
        for f in sorted(fn):
            if f.lower().endswith((".json", ".jsonl", ".csv")) and not f.startswith(("package", "tsconfig", "composer")):
                path = os.path.join(dp, f)
                try:
                    if os.path.getsize(path) <= MAX_BYTES:
                        n += 1
                        yield path
                except OSError:
                    continue
            if n >= MAX_FILES:
                return


def _records(data: Any) -> Iterator[Dict[str, Any]]:
    """Every object that sits in a list (a record of a collection), at any depth."""
    stack = [(data, False)]
    while stack:
        node, in_list = stack.pop()
        if isinstance(node, dict):
            if in_list:
                yield node
            stack.extend((v, False) for v in node.values())
        elif isinstance(node, list):
            stack.extend((v, True) for v in node)


def _load(path: str) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        if path.lower().endswith(".csv"):
            return list(csv.DictReader(fh))
        if path.lower().endswith(".jsonl"):
            out = []
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
            return [r for r in out if isinstance(r, dict)]
        return list(_records(json.load(fh)))


def _short(value: Any) -> bool:
    return isinstance(value, (bool, int)) or (isinstance(value, str) and 0 < len(value) <= 40)


# 09/12, 40 real folders: 55 dominant values, mostly run results ("passed" = true in 89 %) and test fixtures: true
# facts, not anomalies. Booleans and result/fixture folders are left out; data the project ships is kept.
_OUTPUT_PATH = re.compile(r"(?i)(?:^|/)(?:results?|runs?|outputs?|logs?|fixtures?|golden|mocks?|snapshots?|coverage|"
                          r"benchmark_results|reports?|cache|__snapshots__|estimates?)(?:/|$)|(?:^|/|[_.-])(?:results?|reports?|"
                          r"verdicts?|scores?|runs?|logs?)(?:[_.-][^/]*)?\.(?:json|jsonl|csv)$")  # whole words: not "catalog"


_LABEL = re.compile(r"(?i)^(?:label|labels|answer|correct|expected|target|gold|truth|ground_truth|y|is_correct|verdict)$")


def _skews(rel: str, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if _OUTPUT_PATH.search(rel):
        return []
    fields: Dict[str, Counter] = defaultdict(Counter)
    for r in records:
        for k, v in r.items():
            if _short(v) and (not isinstance(v, bool) or _LABEL.search(k)) and k not in _STRUCTURAL:
                fields[k][json.dumps(v, ensure_ascii=False)] += 1
    out = []
    for k, counts in fields.items():
        n = sum(counts.values())
        if n < MIN_RECORDS or not 2 <= len(counts) <= MAX_DISTINCT:
            continue
        top, c = counts.most_common(1)[0]
        if c / n >= DOMINANT_SHARE:
            others = ", ".join("%s×%d" % kv for kv in counts.most_common()[1:4])
            out.append({"kind": "dominant_value", "file": rel, "field": k, "value": top, "count": c, "total": n,
                        "share": c / n, "others": others})
    return out


def _norm_id(x: str) -> str:
    return re.sub(r"^[\w.]+:", "", x).lstrip("-").replace("_", "-").lower()


def _same_name(x: str, y: str) -> bool:
    """Spellings of one name, not a typo (09/12, 40 real folders): fast-mode / fast_mode, --flag / flag, a parent and
    its child id (c2-r2-t2 / c2-r2-t2-1), a namespace (gsd:x / x). "rest-apis" / "rest-api" stays a near miss."""
    a, b = _norm_id(x), _norm_id(y)
    return a == b or b.startswith(a + "-") or a.startswith(b + "-") or b.endswith("-" + a) or a.endswith("-" + b) \
        or y.endswith(":" + x) or x.endswith(":" + y)


def _orphans(rel: str, data: Any, defined: set) -> List[Dict[str, Any]]:
    """String values that look like identifiers, are not defined anywhere, and are one edit away from one that is."""
    out = []
    seen = set()
    for r in _records(data) if not isinstance(data, list) else data:
        if not isinstance(r, dict):
            continue
        for v in r.values():
            vals = v if isinstance(v, list) else [v]
            for x in vals:
                if not isinstance(x, str) or x in defined or x in seen or not (3 <= len(x) <= 40) or " " in x:
                    continue
                if not all(ch.isalnum() or ch in "-_" for ch in x) or "-" not in x and "_" not in x:
                    continue
                close = difflib.get_close_matches(x, defined, n=1, cutoff=0.88)
                if close and not _same_name(x, close[0]):
                    seen.add(x)
                    out.append({"kind": "near_miss_id", "file": rel, "value": x, "closest": close[0]})
    return out


def _ids(data: Any) -> set:
    """Keys of objects and "id" / "slug" / "name" values: what a collection defines."""
    ids: set = set()
    stack = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, (dict, list)) and all(ch.isalnum() or ch in "-_" for ch in k):
                    ids.add(k)
                if k in ("id", "slug", "key", "name") and isinstance(v, str):
                    ids.add(v)
                stack.append(v)
        elif isinstance(node, list):
            stack.extend(node)
    return ids


def scan(root: str, budget_s: float = BUDGET_S) -> List[Dict[str, Any]]:
    t0 = time.time()
    found: List[Dict[str, Any]] = []
    loaded: List[Tuple[str, Any]] = []
    for path in _files(root):
        if time.time() - t0 > budget_s:
            break
        rel = os.path.relpath(path, root)
        try:
            records = _load(path)
            with open(path, encoding="utf-8", errors="replace") as fh:
                raw = json.load(fh) if path.lower().endswith(".json") else None
        except (OSError, ValueError, csv.Error):
            continue
        found += _skews(rel, records)
        if raw is not None:
            loaded.append((rel, raw))
    defined = set().union(*(_ids(d) for _, d in loaded)) if loaded else set()
    for rel, raw in loaded:
        if time.time() - t0 > budget_s:
            break
        found += _orphans(rel, raw, defined)
    found = _grouped(found)
    _mark_documented(root, found)
    found.sort(key=lambda f: (bool(f.get("documented")), f["kind"] != "dominant_value", -f.get("share", 0)))
    return found


def _mark_documented(root: str, found: List[Dict[str, Any]]) -> None:
    """A skew the documentation announces ("114 closed entries out of 120 by design") is said as such and ranked
    last (Codex benchmark 2, 09/12: two clean projects documented their skew)."""
    docs = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in _SKIP and not d.startswith(".")]
        docs += [os.path.join(dp, f) for f in fn if f.lower().endswith((".md", ".rst", ".txt")) and "result" not in f.lower()]
        if len(docs) > 30:
            break
    texts = []
    for d in docs[:30]:
        try:
            with open(d, encoding="utf-8", errors="replace") as fh:
                texts.append((os.path.relpath(d, root), fh.read(200_000)))
        except OSError:
            continue
    for f in found:
        if f["kind"] != "dominant_value":
            continue
        value = str(f["value"]).strip('"')
        numbers = {str(f["count"]), "%d %%" % round(100 * f["share"]), "%d%%" % round(100 * f["share"])}
        for rel, text in texts:
            if re.search(r"(?i)\b%s\b" % re.escape(value), text) and any(n in text for n in numbers):
                f["documented"] = rel
                break


def _grouped(found: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One line for the same field and value found in several files."""
    groups: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = defaultdict(list)
    for f in found:
        groups[(f["kind"], f.get("field", ""), f.get("value", ""))].append(f)
    out = []
    for items in groups.values():
        if len(items) == 1:
            out.append(items[0])
            continue
        first = dict(items[0])
        first["file"] = "%d fichiers (ex. %s)" % (len(items), items[0]["file"])
        if first["kind"] == "dominant_value":
            first["count"], first["total"] = sum(i["count"] for i in items), sum(i["total"] for i in items)
            first["share"] = first["count"] / first["total"]
        out.append(first)
    return out


def format_findings(found: List[Dict[str, Any]]) -> str:
    if not found:
        return ""
    lines = ["DeepThinkAI — données examinées par programme (pas par un modèle) ; faits à vérifier, pas des conclusions :"]
    for f in found[:MAX_FINDINGS]:
        if f["kind"] == "dominant_value":
            lines.append("- %s : champ « %s » = %s dans %d/%d enregistrements (%d %%)%s%s" % (
                f["file"], f["field"], f["value"], f["count"], f["total"], round(100 * f["share"]),
                " ; autres : " + f["others"] if f["others"] else "",
                " — annoncé dans %s" % f["documented"] if f.get("documented") else ""))
        else:
            lines.append("- %s : « %s » est utilisé mais défini nulle part ; le plus proche défini est « %s »" % (
                f["file"], f["value"], f["closest"]))
    if len(found) > MAX_FINDINGS:
        lines.append("- … %d autre(s)" % (len(found) - MAX_FINDINGS))
    return "\n".join(lines)


def main(argv: List[str]) -> int:
    if len(argv) != 2 or not os.path.isdir(argv[1]):
        print("usage: datascan.py FOLDER", file=sys.stderr)
        return 2
    print(format_findings(scan(argv[1])) or "Aucune anomalie de distribution trouvée dans les données de ce dossier.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
