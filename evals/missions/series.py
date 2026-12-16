"""Run a frozen series sequentially: for each (problem, arms in order) run then grade; stop everything at the first run
stopped for quota, isolation or a missing result (no retry in a loop).

  python3 evals/missions/series.py TAG problem:arm,arm problem:arm,arm ...
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scb  # noqa: E402


def main(argv):
    tag, plan = argv[0], [a.split(":") for a in argv[1:]]
    for name, arms in plan:
        for arm in arms.split(","):
            out_dir = os.path.join(scb.RAW, tag, "%s__%s" % (name, arm))
            if not os.path.exists(os.path.join(out_dir, "record.json")):
                scb.run(name, arm, tag=tag)
            rec = scb.grade(out_dir)
            print("SÉRIE", name, arm, "arrêt :" if rec.get("stopped") else "ok", rec.get("stopped") or "", flush=True)
            if rec.get("stopped"):
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
