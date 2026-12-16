"""Agreement between two judges (e.g. 3 Sonnet votes vs Opus) on the same answers, blind to the arm.

  python3 evals/thinking/judges.py TAG[,TAG...] [--second=opus]

Per decisive item: agreement rate and Cohen's kappa on found / not found; per arm: decisive findings counted by each
judge (an arm favoured by one judge only shows up here); and the list of disagreements to read.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(os.path.dirname(HERE), "results", "thinking-raw")
sys.path.insert(0, HERE)
import run  # noqa: E402


def kappa(pairs):
    n = len(pairs)
    if not n:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def main(argv):
    tags = argv[0].split(",")
    second = next((a.split("=", 1)[1] for a in argv[1:] if a.startswith("--second=")), "opus")
    pairs, per_arm, disagreements = [], {}, []
    for tag in tags:
        base = os.path.join(RAW, tag)
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            a, b = os.path.join(d, "judge.json"), os.path.join(d, "judge-%s.json" % second)
            if not (os.path.isfile(a) and os.path.isfile(b)):
                continue
            rec = json.load(open(os.path.join(d, "record.json"), encoding="utf-8"))
            decisive = {k["id"] for k in run._truth(rec)["expected_knowledge"] if k["decisive"]}
            ja, jb = json.load(open(a, encoding="utf-8")), json.load(open(b, encoding="utf-8"))
            sa = {k["id"]: k.get("status_judges", k["status"]) for k in ja.get("knowledge") or []}
            sb = {k["id"]: k.get("status_judges", k["status"]) for k in jb.get("knowledge") or []}
            arm = name.split("__")[-1]
            row = per_arm.setdefault(arm, [0, 0, 0])
            for k in decisive:
                x, y = sa.get(k) == "trouvée", sb.get(k) == "trouvée"
                pairs.append((x, y))
                row[0] += x
                row[1] += y
                row[2] += 1
                if x != y:
                    disagreements.append("%s/%s %s : 3×Sonnet %s, %s %s" % (tag, name, k, sa.get(k), second, sb.get(k)))
    agree = sum(a == b for a, b in pairs) / len(pairs) if pairs else float("nan")
    print("éléments décisifs comparés : %d ; accord %.0f %% ; kappa de Cohen %.2f" % (len(pairs), 100 * agree, kappa(pairs)))
    for arm, (x, y, n) in sorted(per_arm.items()):
        print("  %-12s 3×Sonnet %d/%d   %s %d/%d" % (arm, x, n, second, y, n))
    print("désaccords :")
    for line in disagreements:
        print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
