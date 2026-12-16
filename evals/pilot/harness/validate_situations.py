"""P0 (no model calls): initial and naive workspaces must fail the hidden checks, the reference must pass."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from check_hidden import check  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "situations")


def overlay(situation: str, variant: str | None, dest: str) -> str:
    ws = os.path.join(dest, variant or "initial")
    shutil.copytree(os.path.join(situation, "workspace"), ws)
    if variant:
        shutil.copytree(os.path.join(situation, variant), ws, dirs_exist_ok=True)
    return ws


def hidden_pass(r: dict) -> bool:
    if "s2" in r:
        c = r["s2"]["checks"]
        return all(c.values())
    return r["hidden"]["passed"]


def main() -> int:
    ok = True
    for name in sorted(os.listdir(ROOT)):
        sit = os.path.join(ROOT, name)
        with tempfile.TemporaryDirectory() as tmp:
            res = {v or "initial": check(sit, overlay(sit, v, tmp)) for v in (None, "naive", "reference")}
        verdict = {k: hidden_pass(v) for k, v in res.items()}
        good = verdict == {"initial": False, "naive": False, "reference": True}
        ok &= good
        extra = ""
        if "visible" in res["initial"]:
            extra = " | visible tests initially pass: %s" % res["initial"]["visible"]["passed"]
        print("%-22s hidden pass -> %s  %s%s" % (name, json.dumps(verdict), "OK" if good else "PROBLEM", extra))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
