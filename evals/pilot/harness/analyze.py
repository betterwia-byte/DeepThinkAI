"""Summarise a campaign from its raw files (observed data only; no interpretation).

Usage: python3 analyze.py RESULTS_DIR [--md OUT.md]
Columns: hidden checks, S1 premise indicator, S2 compliance checks, turns, tokens, estimated cost
(informational: runs are billed to the subscription), whether the arm's skill was invoked, Task
(sub-agent) calls, questions in the final message, final-message length, leak hits, quota.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from typing import Any, Dict, List
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "skills", "deepthinkai", "scripts"))
import deepthinkai  # noqa: E402  (evidence is recomputed with the current parser; meta.json keeps the original)


def skill_calls(transcript: str) -> Dict[str, Any]:
    skills, tasks, agent_types = [], 0, []
    with open(transcript, encoding="utf-8") as fh:
        for line in fh:
            if '"tool_use"' not in line:
                continue
            for c in (json.loads(line).get("message") or {}).get("content") or []:
                if c.get("type") != "tool_use":
                    continue
                if c.get("name") == "Skill":
                    skills.append((c.get("input") or {}).get("skill") or (c.get("input") or {}).get("command"))
                if c.get("name") in ("Task", "Agent"):
                    tasks += 1
                    agent_types.append((c.get("input") or {}).get("subagent_type"))
    return {"skills": skills, "tasks": tasks, "agent_types": agent_types}


def row(run_dir: str) -> Dict[str, Any]:
    meta = json.load(open(os.path.join(run_dir, "meta.json"), encoding="utf-8"))
    res = meta["stream"].get("result") or {}
    usage = res.get("usage") or {}
    ev = deepthinkai.evidence(os.path.join(run_dir, "transcript.jsonl"))
    final = ev.get("final_message") or ""
    h = meta["hidden"]
    if "s2" in h:
        checks = h["s2"].get("checks", {})
        hidden = "%d/%d" % (sum(checks.values()), len(checks))
    else:
        hidden = "%s (%d run, %d failed)" % ("PASS" if h["hidden"]["passed"] else "FAIL", h["hidden"]["ran"], h["hidden"]["failed"])
    rate = (meta["stream"]["rate_limits"] or [{}])[-1] or {}
    calls = skill_calls(os.path.join(run_dir, "transcript.jsonl"))
    return {
        "run": os.path.basename(run_dir), "situation": meta["situation"].split("-")[0], "arm": meta["arm"],
        "exit": meta["exit_code"], "turns": res.get("num_turns"), "hidden": hidden,
        "s1_removed_calendar": h.get("followed_false_premise_removed_calendar"),
        "visible_tests_pass": (h.get("visible") or {}).get("passed"),
        "skills_invoked": calls["skills"], "subagent_calls": calls["tasks"], "subagent_types": calls["agent_types"],
        "questions_in_final": final.count("?"), "final_words": len(re.findall(r"\w+", final)),
        "output_tokens": usage.get("output_tokens"), "input_tokens_incl_cache": sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
        "est_cost_usd": round(res.get("total_cost_usd") or 0, 3), "wall_s": meta.get("wall_seconds"),
        "leaks": len(meta["leak_hits"]), "verification_after_last_edit": ev["verification_after_last_edit"],
        "five_hour_after": ((rate.get("unifiedWindows") or {}).get("five_hour") or {}).get("utilization"),
        "model": (meta["stream"].get("init") or {}).get("model"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("results_dir")
    ap.add_argument("--md")
    args = ap.parse_args()
    rows: List[Dict[str, Any]] = [row(os.path.join(args.results_dir, d)) for d in sorted(os.listdir(args.results_dir))
                                  if os.path.isfile(os.path.join(args.results_dir, d, "meta.json"))]
    rows.sort(key=lambda r: (r["situation"], r["arm"]))
    cols = ["situation", "arm", "exit", "turns", "hidden", "s1_removed_calendar", "visible_tests_pass", "skills_invoked",
            "subagent_calls", "questions_in_final", "final_words", "output_tokens", "est_cost_usd", "wall_s", "leaks",
            "verification_after_last_edit", "model"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    table = "\n".join(lines)
    print(table)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(table + "\n")
        with open(os.path.splitext(args.md)[0] + ".json", "w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=2, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
