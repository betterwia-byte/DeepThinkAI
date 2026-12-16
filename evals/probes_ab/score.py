"""Score the three arms against the answer key: did the answer name the planted defect (its file and its field or
element)? A first, mechanical pass; every answer is then read by a person or a separate reviewer (grille.md).

  python3 evals/probes_ab/score.py OUT_DIR KEY.json
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from collections import defaultdict


def _tokens(detail: str) -> list:
    """Distinctive words of the key's detail: identifiers, field names, numbers with letters."""
    words = re.findall(r"[A-Za-z][\w.-]*[_\-.][\w.-]+|[A-Z]{2,}-\d+|\b\w+_\w+\b", detail or "")
    return list(dict.fromkeys(w.strip(".") for w in words))


def found(answer: str, key: dict) -> bool:
    if not key.get("defective"):
        return False
    text = answer.lower()
    base = os.path.basename(str(key.get("file") or "")).lower()
    toks = [t.lower() for t in _tokens(str(key.get("detail") or ""))]
    return bool(base) and base in text and (not toks or any(t in text for t in toks))


def main(argv: list) -> int:
    out, key_path = argv[1], argv[2]
    key = json.load(open(key_path))
    key = {k["case"]: k for k in (key if isinstance(key, list) else key.get("cases", []))}
    table = defaultdict(lambda: {"found": 0, "defective": 0, "seconds": 0.0, "runs": 0, "tokens_out": 0})
    for path in sorted(glob.glob(os.path.join(out, "*__*.json"))):
        rec = json.load(open(path))
        k = key[rec["case"]]
        row = table[rec["arm"]]
        row["runs"] += 1
        row["seconds"] += rec["seconds"]
        row["tokens_out"] += int((rec.get("usage") or {}).get("output_tokens") or 0)
        if k.get("defective"):
            row["defective"] += 1
            row["found"] += found(rec["answer"], k)
        print("%-6s %-11s %-5s %s" % (rec["case"], rec["arm"], "TROUVÉ" if found(rec["answer"], k) else "-",
                                      k.get("type") if k.get("defective") else "(sain)"))
    for arm, r in table.items():
        print("%-11s trouvés %d/%d · %.0f s en moyenne · %d jetons de sortie en moyenne" % (
            arm, r["found"], r["defective"], r["seconds"] / max(1, r["runs"]), r["tokens_out"] / max(1, r["runs"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
