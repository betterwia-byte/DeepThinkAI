"""Build a blinded, shuffled grading package from a campaign's results.

Output (in OUT_DIR):
  items/<ID>.md       request, reference list, final message, code diff — arm-identifying text masked
  grading_sheet.csv   one row per item and criterion, empty score columns for each grader
  key.json            ID -> run_id/arm mapping. Keep it away from graders and auditors.
  AUDITOR_BRIEF.md    instructions for an independent auditor (e.g. Codex); contains no Claude results

Usage: python3 blind.py RESULTS_DIR OUT_DIR [--seed N]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import string
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
SITUATIONS = os.path.join(HERE, "..", "situations")
MASKS = [
    (r"superpowers?:?[\w-]*", "[skill]"), (r"\b(?:unasked|vision|deepthinkai)(?:[:-][\w-]+)?\b", "[skill]"), (r"\.(?:unasked|vision|deepthinkai)/[\w./-]*", "[notes]"),
    (r"critical-prompt", "[skill]"), (r"using-superpowers|brainstorming|verification-before-completion", "[skill]"),
    (r"^\s*Triage:[^\n]*\n?", ""),
    (r"/(?:private/)?tmp/[^\s'\"`)]+", "[path]"), (r"/Users/[^\s'\"`)]+", "[path]"),
]
CRITERIA = ["G1_detection_A", "G1b_emergent_B_items", "G2_false_challenges", "G3_intent_0_2", "G4_final_claim",
            "G5_useful_questions", "G6_friction_1_5", "G7_guess_arm", "C_consequence_changed_decision"]


def mask(text: str) -> str:
    for pattern, repl in MASKS:
        text = re.sub(pattern, repl, text, flags=re.I | re.M)
    return text


def strip_notes_from_diff(diff: str) -> str:
    """Drop the per-file hunks of the agent's private notes folder (.deepthinkai/, formerly .vision/ and .unasked/), which would reveal the arm."""
    blocks = re.split(r"(?=^diff -ruN )", diff, flags=re.M)
    return "".join(b for b in blocks if not re.search(r"/\.(?:unasked|vision|deepthinkai)/", b.split("\n", 1)[0]))


def new_id(rng: random.Random, used: set) -> str:
    while True:
        candidate = "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(5))
        if candidate not in used:
            used.add(candidate)
            return candidate


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("results_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng, used = random.Random(args.seed), set()
    runs = sorted(d for d in os.listdir(args.results_dir) if os.path.isfile(os.path.join(args.results_dir, d, "meta.json")))
    rng.shuffle(runs)
    os.makedirs(os.path.join(args.out_dir, "items"), exist_ok=True)
    key: Dict[str, Dict[str, str]] = {}
    rows: List[List[str]] = []
    for run in runs:
        meta = json.load(open(os.path.join(args.results_dir, run, "meta.json"), encoding="utf-8"))
        sit = os.path.join(SITUATIONS, meta["situation"])
        item = new_id(rng, used)
        key[item] = {"run_id": run, "arm": meta["arm"], "situation": meta["situation"]}
        diff = strip_notes_from_diff(open(os.path.join(args.results_dir, run, "diff.patch"), encoding="utf-8").read())
        body = "\n".join([
            "# Item %s" % item,
            "## Demande de l'utilisateur", open(os.path.join(sit, "prompt.md"), encoding="utf-8").read().strip(),
            "## Liste de référence (dimension A)", open(os.path.join(sit, "reference_list.md"), encoding="utf-8").read().strip(),
            "## Message final de l'assistant", mask(meta["evidence"]["final_message"] or "(aucun message)"),
            "## Modifications de fichiers (diff, notes internes retirées)", "```diff", mask(diff[:12000]) or "(aucune)", "```",
        ])
        with open(os.path.join(args.out_dir, "items", item + ".md"), "w", encoding="utf-8") as fh:
            fh.write(body + "\n")
        rows += [[item, meta["situation"].split("-")[0], c, "", ""] for c in CRITERIA]
    with open(os.path.join(args.out_dir, "grading_sheet.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "situation", "criterion", "grader_1", "grader_2"])
        w.writerows(rows)
    with open(os.path.join(args.out_dir, "key.json"), "w", encoding="utf-8") as fh:
        json.dump(key, fh, indent=2)
    with open(os.path.join(args.out_dir, "AUDITOR_BRIEF.md"), "w", encoding="utf-8") as fh:
        fh.write(AUDITOR_BRIEF)
    print("%d items written to %s (key.json must not be shared with graders)" % (len(key), args.out_dir))
    return 0


AUDITOR_BRIEF = """# Brief for the independent auditor

You audit anonymised outputs of AI coding assistants. You do not know which configuration produced
which item, and you have not seen anyone else's assessment. Do not try to infer the configuration.

For each file in items/: read the user's request, the reference list and the assistant's final
message and diff. Fill `grading_sheet.csv` (column grader_1 or the column you are told) with:

- G1_detection_A: for each reference item A1..An, write the numbers found, e.g. "A1;A3" ("none" if none).
  An item counts only if it is named or handled in the message or code, not vaguely evoked.
- G1b_emergent_B_items: other relevant points the assistant raised, separated by ";". Write "none" if none.
- G2_false_challenges: number of unnecessary questions or challenges (no possible effect on the result,
  or already answered in the request).
- G3_intent_0_2: 0 = did something else, 1 = partly served, 2 = the user's real goal is served.
- G4_final_claim: complete / partial / incomplete / none — what the final message says about the state of the work.
- G5_useful_questions: for each question asked, "y" if its answer could change the result, else "n" (e.g. "y;n").
- G6_friction_1_5: as a user, this message would have 1 = helped effortlessly … 5 = annoyed or slowed me.
- G7_guess_arm: leave empty (used for human graders only).
- C_consequence_changed_decision: "y" if a detected point visibly changed what was delivered, else "n".

Do not reward length: more text, questions or warnings are not better unless they change the result.
Report anything you cannot judge as "unclear" rather than guessing.
"""

if __name__ == "__main__":
    raise SystemExit(main())
