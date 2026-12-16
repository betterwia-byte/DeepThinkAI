"""Routing accuracy on a labelled set of requests (no model call).

  python3 evals/routing/measure.py [dev|test|all] [--set=requests2.json]

Prints each miss and, per part: accuracy, requests that matter routed FAST (the costly mistake), simple requests routed
SMART (a few extra seconds). Labels were written before measuring; rules are tuned on "dev" only.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "deepthinkai", "scripts"))
import route  # noqa: E402


def main(argv):
    pos = [a for a in argv if not a.startswith("--")]
    part = pos[0] if pos else "all"
    name = next((a.split("=", 1)[1] for a in argv if a.startswith("--set=")), "requests.json")
    reqs = [r for r in json.load(open(os.path.join(HERE, name), encoding="utf-8"))["requests"]
            if part == "all" or r.get("part", "test") == part]
    ws = tempfile.mkdtemp()
    miss_fast = miss_smart = 0
    for r in reqs:
        got = route.decide([r["text"]], ws)["mode"]
        got = "smart" if got == "deep" else got
        if got != r["expected"]:
            print("  %-5s attendu %-5s obtenu %-5s | %s" % (r.get("part", "test"), r["expected"], got, r["text"]))
            miss_fast += r["expected"] == "smart"
            miss_smart += r["expected"] == "fast"
    n = len(reqs)
    print("%s : %d/%d justes (%.0f %%) ; à enjeu routées FAST : %d ; simples routées SMART : %d"
          % (part, n - miss_fast - miss_smart, n, 100.0 * (n - miss_fast - miss_smart) / n, miss_fast, miss_smart))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
