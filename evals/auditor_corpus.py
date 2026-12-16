"""Auditor claims check replayed on the benchmark's own answer sessions (real tool calls, real final answers).

  python3 evals/auditor_corpus.py [--show=N]

Each answer session of evals/results/thinking-raw/ is a complete journal (stream-json): what the session did is
known. A flagged claim there is a candidate false alarm, to read. This corpus was never used to tune the Auditor.
"""
import collections
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "deepthinkai", "scripts"))
import claims  # noqa: E402
import llm  # noqa: E402


def sessions():
    for f in sorted(glob.glob(os.path.join(HERE, "results", "thinking-raw", "*", "*", "calls", "*answer*.jsonl"))):
        p = llm._parse(f)
        text = ((p["result"] or {}).get("result") or "").strip()
        if text:
            yield f, text, p["actions"]


def main(argv):
    show = int(next((a.split("=")[1] for a in argv if a.startswith("--show=")), "0"))
    n = flagged = 0
    by_kind = collections.Counter()
    examples = []
    for f, text, acts in sessions():
        n += 1
        bad = [c for c in claims.check_claims(text, acts) if c["verdict"] in claims._FLAGGED]
        if bad:
            flagged += 1
            for c in bad:
                by_kind[(c["kind"], c["verdict"])] += 1
            examples.append((f.split("thinking-raw/")[1], bad))
    print("sessions : %d ; avec au moins un signalement : %d (%.1f %%)" % (n, flagged, 100.0 * flagged / max(n, 1)))
    for (kind, verdict), k in by_kind.most_common():
        print("  %-12s %-12s %d" % (kind, verdict, k))
    for path, bad in examples[:show]:
        print("--", path)
        for c in bad:
            print("   %s %s %s | %s" % (c["kind"], c["object"], c["verdict"], str(c.get("sentence", ""))[:160]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
