"""Analysis of a mission series (evals/missions/scb.py): per problem, arm and checkpoint, the hidden tests, the true
regressions, code quality and resources.

  python3 evals/missions/analyze.py TAG            tables (markdown)
  python3 evals/missions/analyze.py TAG --failures the failing hidden tests, grouped by test function
  python3 evals/missions/analyze.py TAG --fate     what became of each requirement (hidden test) over the mission

True regression: a hidden test of checkpoint i that passed when graded at checkpoint i and fails at a later
checkpoint j (the agent broke what worked). Distinct from a test that never passed (requirement missed from the start).
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RAW = os.environ.get("DT_EVAL_RAW") or os.path.join(REPO, "evals", "results", "missions-raw")


def records(tag):
    base = os.path.join(RAW, tag)
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name, "record.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                yield json.load(f)


def _file_of(nid):
    m = re.search(r"test_checkpoint_(\d+)\.py", nid)
    return int(m.group(1)) if m else 0


def regressions(grades):
    """{checkpoint j: [test ids of earlier checkpoints that passed at their own checkpoint and fail at j]}"""
    passed_at_own = {}
    for g in grades:
        for nid, out in (g.get("outcomes") or {}).items():
            if _file_of(nid) == g["checkpoint"] and out == "passed":
                passed_at_own[nid] = g["checkpoint"]
    out = {}
    for g in grades:
        broken = [nid for nid, o in (g.get("outcomes") or {}).items()
                  if o != "passed" and nid in passed_at_own and passed_at_own[nid] < g["checkpoint"]]
        out[g["checkpoint"]] = sorted(broken)
    return out


def never_passed(grades):
    """Hidden tests of each checkpoint that failed at their own checkpoint (missed or misunderstood requirements)."""
    out = {}
    for g in grades:
        out[g["checkpoint"]] = sorted(nid for nid, o in (g.get("outcomes") or {}).items()
                                      if _file_of(nid) == g["checkpoint"] and o != "passed")
    return out


FATES = ("réussi d'emblée", "corrigé plus tard", "jamais réussi", "cassé puis réparé", "cassé, non réparé")


def fate(grades):
    """For each hidden test, its history from its own checkpoint to the last graded one: passed at once and kept,
    fixed at a later checkpoint (with the delay in checkpoints), never passed, broken then repaired, broken for good.
    Returns {test id: (fate, delay or None)}."""
    history = defaultdict(list)
    for g in sorted(grades, key=lambda g: g["checkpoint"]):
        for nid, o in (g.get("outcomes") or {}).items():
            if _file_of(nid) <= g["checkpoint"]:
                history[nid].append((g["checkpoint"], o == "passed"))
    out = {}
    for nid, h in history.items():
        oks = [ok for _, ok in h]
        if all(oks):
            out[nid] = (FATES[0], None)
        elif not any(oks):
            out[nid] = (FATES[2], None)
        elif not oks[0]:
            first = next(k for k, ok in h if ok)
            out[nid] = (FATES[1], first - h[0][0])
        else:
            out[nid] = (FATES[3] if oks[-1] else FATES[4], None)
    return out


def fate_table(tag):
    lines = ["| Problème | Bras | Exigences | " + " | ".join(FATES) + " | Délai moyen de correction (étapes) |",
             "|" + "---|" * (4 + len(FATES))]
    for rec in records(tag):
        f = fate(rec.get("grades") or [])
        c = Counter(v[0] for v in f.values())
        delays = [d for _, d in f.values() if d]
        lines.append("| %s | %s | %d | %s | %s |" % (rec["problem"], rec["arm"], len(f),
                                                      " | ".join(str(c[x]) for x in FATES),
                                                      "%.1f" % (sum(delays) / len(delays)) if delays else "–"))
    return "\n".join(lines)


def _tokens(usage):
    u = usage or {}
    return sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                        "cache_read_input_tokens"))


def table(tag):
    lines = ["| Problème | Bras | Étape | Strict | Isolé | Core | Tests de l'étape | Régressions vraies | Min | Outils | "
             "Coût éq. $ | Lignes | Part code complexe |", "|" + "---|" * 13]
    totals = defaultdict(Counter)
    for rec in records(tag):
        grades = {g["checkpoint"]: g for g in rec.get("grades") or []}
        reg = regressions(rec.get("grades") or [])
        for c in rec["checkpoints"]:
            g = grades.get(c["checkpoint"], {})
            q = g.get("quality") or {}
            lines.append("| %s | %s | %d | %s | %s | %s | %s | %d | %.1f | %d | %.2f | %s | %s |" % (
                rec["problem"], rec["arm"], c["checkpoint"], "✓" if g.get("strict") else "✗",
                "✓" if g.get("iso") else "✗", "✓" if g.get("core") else "✗", g.get("pass_new"),
                len(reg.get(c["checkpoint"], [])), c["seconds"] / 60, c.get("tool_calls") or 0,
                c.get("cost_usd_equivalent") or 0, q.get("loc", ""), q.get("share_in_complex_functions", "")))
            t = totals[rec["arm"]]
            t["checkpoints"] += 1
            t["strict"] += bool(g.get("strict"))
            t["iso"] += bool(g.get("iso"))
            t["core"] += bool(g.get("core"))
            t["regressions"] += len(reg.get(c["checkpoint"], []))
            t["seconds"] += c["seconds"]
            t["cost_cents"] += round(100 * (c.get("cost_usd_equivalent") or 0))
            t["tokens"] += _tokens(c.get("usage"))
    lines += ["", "| Bras | Étapes | Strict | Isolé | Core | Régressions vraies | Minutes | Coût éq. $ | Jetons (M) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for arm, t in sorted(totals.items()):
        lines.append("| %s | %d | %d | %d | %d | %d | %.0f | %.2f | %.1f |" % (
            arm, t["checkpoints"], t["strict"], t["iso"], t["core"], t["regressions"], t["seconds"] / 60,
            t["cost_cents"] / 100, t["tokens"] / 1e6))
    return "\n".join(lines)


def failures(tag):
    out = []
    for rec in records(tag):
        grades = rec.get("grades") or []
        reg = regressions(grades)
        never = never_passed(grades)
        out.append("## %s — %s" % (rec["problem"], rec["arm"]))
        for g in grades:
            k = g["checkpoint"]
            cats = g.get("categories") or {}
            groups = Counter(re.sub(r"\[.*\]$", "", nid) + " (%s)" % cats.get(nid, "?") for nid in never.get(k, []))
            out.append("- étape %d : %d tests de l'étape en échec, %d régressions vraies" % (
                k, len(never.get(k, [])), len(reg.get(k, []))))
            out += ["  - %s × %d" % (name, n) for name, n in groups.most_common()]
            out += ["  - RÉGRESSION %s" % nid for nid in reg.get(k, [])[:20]]
    return "\n".join(out)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if "--failures" in argv:
        print(failures(argv[0]))
    elif "--fate" in argv:
        print(fate_table(argv[0]))
    else:
        print(table(argv[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
