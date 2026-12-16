"""Which program looks at what, and when. No model call; facts only, never instructions.

  on a tree that arrived (clone, download, extraction):  datascan (distributions), probe_data (structure, logic, time),
                                                         probe_tests (tests that cannot fail), probe_docs (docs vs repo)
  on a test file Claude has just written:                probe_tests, strict (every test without an assertion)

Each probe has its own time budget; at most MAX_PER_PROBE findings each and MAX_TOTAL in all reach Claude (research
09/12: a few false alarms teach an agent to ignore every alarm; ranking and caps matter more than more checks).
"""
from __future__ import annotations

import os
import time
from typing import Callable, Dict, List, Tuple

import datascan
import probe_data
import probe_docs
import probe_tests

MAX_PER_PROBE = 3
MAX_TOTAL = 8
HEADER = "DeepThinkAI — faits mesurés par programme (pas par un modèle) sur %s ; à vérifier, pas des conclusions :"


def _datascan_lines(root: str, budget: float) -> List[str]:
    text = datascan.format_findings(datascan.scan(root, budget_s=budget))
    return [l[2:] for l in text.splitlines()[1:] if l.startswith("- ") and not l.startswith("- …")]


PROBES: List[Tuple[str, Callable[[str, float], List[str]]]] = [
    ("données", _datascan_lines),
    ("structure", lambda r, b: [probe_data.describe(f) for f in probe_data.scan(r, budget_s=b)]),
    ("tests", lambda r, b: [probe_tests.describe(f) for f in probe_tests.scan(r, budget_s=b)]),
    ("documentation", lambda r, b: [probe_docs.describe(f) for f in probe_docs.scan(r, budget_s=b)]),
]


def run_tree(root: str, budget_s: float = 6.0) -> Dict[str, List[str]]:
    """Findings per probe for a folder, within the total budget."""
    out: Dict[str, List[str]] = {}
    end = time.time() + budget_s
    for name, fn in PROBES:
        left = end - time.time()
        if left <= 0.2:
            break
        try:
            lines = fn(root, min(left, budget_s / 2))
        except (OSError, ValueError, RecursionError, UnicodeError):
            continue  # one probe failing must not hide the others
        if lines:
            out[name] = lines
    return out


def format_tree(label: str, found: Dict[str, List[str]]) -> str:
    if not found:
        return ""
    lines, total = [HEADER % label], 0
    for name, items in found.items():
        for item in items[:MAX_PER_PROBE]:
            if total >= MAX_TOTAL:
                break
            lines.append("- [%s] %s" % (name, item))
            total += 1
        if len(items) > MAX_PER_PROBE:
            lines.append("- [%s] … %d autre(s)" % (name, len(items) - MAX_PER_PROBE))
    return "\n".join(lines)


def check_written_test(path: str) -> str:
    """After Claude writes a test file: tests that cannot fail, every one of them."""
    if not os.path.isfile(path) or not (probe_tests._PY_TEST.match(os.path.basename(path)) or probe_tests._JS_TEST.search(path)):
        return ""
    found = probe_tests.scan(path, strict=True)
    if not found:
        return ""
    return ("DeepThinkAI — fait mesuré par programme sur le fichier de test que tu viens d'écrire : "
            + probe_tests.describe(found[0]) + ". Un test qui ne peut pas échouer ne prouve rien s'il passe.")
