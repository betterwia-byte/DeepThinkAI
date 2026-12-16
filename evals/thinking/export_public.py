"""Copy the judged results of chosen tags into the repository, without machine paths, so that anyone can recompute
the published tables (audit 07/12: the validation numbers could not be checked from the repository).

  python3 evals/thinking/export_public.py TAG[,TAG...]
  python3 evals/thinking/aggregate.py ARMS SCENARIOS --tags=TAG --raw=evals/results/thinking/public

Kept per run: record.json (request, answer, arm, duration, routing), judge.json (majority verdict), judge-votes*.json
(every vote), judge-opus.json when present. Temporary folder paths are replaced by "<copie>"; nothing else is changed.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(os.path.dirname(HERE), "results", "thinking-raw")
PUBLIC = os.path.join(os.path.dirname(HERE), "results", "thinking", "public")
KEEP = ("record.json", "judge.json", "judge-votes.json", "judge-opus.json", "judge-votes-opus.json")
_PATHS = re.compile(r"(?:/private)?/var/folders/[^\s\"'`]+?/(?:dt-[\w-]+|tmp\w*)/(?:projet/)?|/Users/[^/\s\"'`]+/")


def scrub(text: str) -> str:
    return _PATHS.sub("<copie>/", text)


def main(argv):
    n = 0
    for tag in argv[0].split(","):
        for name in sorted(os.listdir(os.path.join(RAW, tag))):
            src = os.path.join(RAW, tag, name)
            if not os.path.isfile(os.path.join(src, "judge.json")):
                continue
            dst = os.path.join(PUBLIC, tag, name)
            os.makedirs(dst, exist_ok=True)
            for f in KEEP:
                if os.path.isfile(os.path.join(src, f)):
                    with open(os.path.join(src, f), encoding="utf-8") as fh:
                        body = scrub(fh.read())
                    json.loads(body)  # still valid JSON
                    with open(os.path.join(dst, f), "w", encoding="utf-8") as fh:
                        fh.write(body)
            n += 1
    print("%d exécutions exportées dans %s" % (n, os.path.relpath(PUBLIC)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
