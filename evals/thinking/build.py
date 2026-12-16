"""Build and freeze the thinking scenarios. Usage: python3 evals/thinking/build.py [--check | --freeze-final]

--check rebuilds in place and fails if any frozen file changed (MANIFEST.json): criteria cannot move after results.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_dev  # noqa: E402
import build_hard  # noqa: E402
import build_validation  # noqa: E402
from buildlib import ROOT, manifest  # noqa: E402


def main():
    build_dev.build()
    build_hard.build()
    build_validation.build()
    current = manifest()
    path = os.path.join(ROOT, "MANIFEST.json")
    if "--check" in sys.argv:
        with open(path) as f:
            frozen = json.load(f)
        with open(os.path.join(ROOT, "MANIFEST-final.json")) as f:  # final sets, frozen 07/12 (tags final-set-frozen, final2-set-frozen)
            frozen.update(json.load(f)["files"])
        # a frozen file must be unchanged; files added to the open development set are not an error (audit 07/12)
        changed = sorted(k for k, v in frozen.items() if current.get(k) != v)
        print("OK : jeux figés identiques au gel (%d fichiers)" % len(frozen) if not changed else "MODIFIÉ : %s" % changed)
        return 0 if not changed else 1
    if "--freeze-final" in sys.argv:
        files = {k: v for k, v in current.items() if k.startswith(("final/", "final2/", "truth/final/", "truth/final2/"))}
        with open(os.path.join(ROOT, "MANIFEST-final.json"), "w") as f:
            json.dump({"tags": ["final-set-frozen", "final2-set-frozen"], "files": files}, f, indent=1)
        print("%d fichiers des jeux finaux figés" % len(files))
        return 0
    with open(path, "w") as f:
        json.dump(current, f, indent=1)
    print("%d fichiers figés" % len(current))
    return 0


if __name__ == "__main__":
    sys.exit(main())
