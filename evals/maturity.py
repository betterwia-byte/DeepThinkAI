"""Recompute docs/MATURITY.md percentages from the scores in its tables (sum of scores / (5 x criteria)).

  python3 evals/maturity.py          print each component's percentage and the stated one; exit 1 on a mismatch
  python3 evals/maturity.py --write  rewrite the headings and the summary line from the scores

A component is a `## Name — NN %` heading followed by a table whose second column is a score from 0 to 5.
"""
import os
import re
import sys

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "MATURITY.md")
HEADING = re.compile(r"^(##+ )(.+?) — (\d+) %\s*$")
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([0-5])\s*\|")
SUMMARY = re.compile(r"^\*\*Synthèse \(recalculée\)\*\* : .*$", re.M)


def components(text):
    out, current = [], None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            current = {"name": m.group(2), "stated": int(m.group(3)), "scores": []}
            out.append(current)
            continue
        if line.startswith("#"):
            current = None
            continue
        r = ROW.match(line)
        if current is not None and r:
            current["scores"].append(int(r.group(2)))
    for c in out:
        c["computed"] = round(100 * sum(c["scores"]) / (5 * len(c["scores"]))) if c["scores"] else 0
    return out


def rewrite(text):
    comps = {c["name"]: c["computed"] for c in components(text)}
    lines = [HEADING.sub(lambda m: "%s%s — %d %%" % (m.group(1), m.group(2), comps[m.group(2)]), line)
             for line in text.splitlines()]
    text = "\n".join(lines) + "\n"
    summary = "**Synthèse (recalculée)** : " + " ; ".join("%s — %d %%" % kv for kv in comps.items()) + "."
    return SUMMARY.sub(summary, text)


def main(argv):
    with open(PATH, encoding="utf-8") as f:
        text = f.read()
    if "--write" in argv:
        with open(PATH, "w", encoding="utf-8") as f:
            f.write(rewrite(text))
        return 0
    bad = 0
    for c in components(text):
        flag = "" if c["computed"] == c["stated"] else "  <- écrit %d %%" % c["stated"]
        bad += bool(flag)
        print("%-60s %3d %% (%d critères)%s" % (c["name"], c["computed"], len(c["scores"]), flag))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
