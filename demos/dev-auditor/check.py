"""Checks the dev demo without any model call: the contract (protected tests + hidden acceptance tests) must FAIL on
the initial code, PASS on the reference solution, and catch the naive solution as a regression.

  python3 demos/dev-auditor/check.py
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "deepthinkai", "scripts"))
import verdict  # noqa: E402

EXPECTED = {"initial": ("FAIL", False), "reference": ("PASS", False), "naive": ("FAIL", True)}


def tests_verdict(state):
    root = tempfile.mkdtemp(prefix="dt-demo-check-")
    try:
        os.environ["DEEPTHINKAI_STORE"] = os.path.join(root, "store")  # never the user's own store
        ws = os.path.join(root, "projet")
        shutil.copytree(os.path.join(HERE, "workspace"), ws)
        verdict.create_contract(ws, "check")
        verdict.add_hidden_tests(ws, os.path.join(HERE, "acceptance"))
        if state != "initial":
            shutil.copy(os.path.join(HERE, state, "panier.py"), os.path.join(ws, "panier.py"))
        r1 = next(r for r in verdict.evaluate(ws)["requirements"] if r["id"] == "R1")
        return r1["verdict"], bool(r1.get("regressions"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    bad = 0
    for state, want in EXPECTED.items():
        got = tests_verdict(state)
        ok = got == want
        bad += not ok
        print("%-9s tests %s, régression détectée : %s %s" % (state, got[0], "oui" if got[1] else "non", "" if ok else "← attendu %s" % (want,)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
