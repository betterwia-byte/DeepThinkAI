#!/usr/bin/env python3
"""Stand-in for `claude -p` in tests: plays each DeepThinkAI role from canned JSON, logs what it received."""
import json
import os
import sys

args = sys.argv[1:]
def opt(name, default=""):
    return args[args.index(name) + 1] if name in args else default

prompt, system, tools = opt("-p"), opt("--append-system-prompt"), opt("--tools")
log_dir = os.environ.get("FAKE_LOG_DIR", ".")
role = ("interpreter" if "ROLE: interpreter" in system else "challenger" if "ROLE: challenger" in system
        else "explorer" if "Neutral brief" in prompt else "executor")
with open(os.path.join(log_dir, "calls.jsonl"), "a") as fh:
    fh.write(json.dumps({"role": role, "prompt": prompt, "system": system, "tools": tools, "cwd": os.getcwd(),
                         "max_turns": opt("--max-turns")}) + "\n")

CLAIM = "le test casse parce que Python 3.12 a changé calendar.monthrange"
if role == "interpreter":
    leaky = os.environ.get("FAKE_LEAK") == "always" or (os.environ.get("FAKE_LEAK") == "once" and "repeated the user's claims" not in prompt)
    out = {"goal": "réparer le calcul des échéances", "hard_constraints": ["sans le module calendar"], "claims": [CLAIM],
           "proposed_method": "réécrire sans calendar", "user_knowledge": [{"topic": "python", "state": "asserted", "evidence": "3.12"}],
           "complexity": os.environ.get("FAKE_COMPLEXITY", "complex"), "complexity_reason": "x",
           "neutral_brief": ("Réécrire car " + CLAIM) if leaky else "Pourquoi test_due_date échoue-t-il ? Que faut-il pour corriger ?"}
elif role == "explorer":
    out = {"facts": [{"statement": "month 0 passed to monthrange", "evidence": "dates.py:9", "status": "observed"}],
           "dimensions": ["dates"], "approaches": [{"name": "fix index", "tradeoff": "one line"}], "success_conditions": [], "could_not_check": []}
elif role == "challenger":
    payload = json.loads(prompt)
    last = payload["user_messages"][-1]
    invalid = ["A1"] if "jamais" in last else []
    out = {"understood": "réparer les échéances", "claims": [{"claim": CLAIM, "verdict": "contradicted", "evidence": "mois 0"}],
           "discoveries": ["le mois 0 vient de add_months"], "missing_knowledge": [{"point": "IllegalMonthError", "why_it_matters": "vraie cause", "knowledge_state": "not_assessed"}],
           "directions": [{"id": "D1", "summary": "corriger l'indice", "tradeoff": "garde calendar"}, {"id": "D2", "summary": "réécrire", "tradeoff": "risque"}],
           "chosen_direction": "D2" if invalid else "D1", "why": "moins risqué",
           "questions": [] if len(payload["user_messages"]) > 1 else [{"question": "Garder calendar ?", "why": "change la méthode", "default_if_unanswered": "on le garde"}],
           "assumptions": [{"id": "A1", "text": "calendar peut rester", "invalidated_if": "l'utilisateur l'interdit"}],
           "invalidated": invalid, "redo": "retirer calendar" if invalid else "",
           "enriched_request": "Corriger add_months sans le module calendar. " + " ".join(payload["user_messages"])}
else:
    open(os.path.join(os.getcwd(), "out.txt"), "w").write("done")
    out = None

if os.environ.get("FAKE_BADJSON") == role:
    text = "this is not json"
elif out is None:
    text = os.environ.get("FAKE_REPORT") or "Fait : out.txt écrit. Vérifié : cat out.txt."
else:
    text = json.dumps(out, ensure_ascii=False)
rate = {"status": "allowed", "isUsingOverage": os.environ.get("FAKE_OVERAGE") == "1", "unifiedWindows": {}}
events = [{"type": "system", "subtype": "init", "model": "fake", "tools": tools.split(",") if tools else []},
          {"type": "rate_limit_event", "rate_limit_info": rate}]
if role == "executor":
    events += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": "out.txt", "content": "done"}}]}},
               {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "w1", "is_error": False}]}}]
events += [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}},
           {"type": "result", "subtype": "success", "result": text, "num_turns": 1, "usage": {"output_tokens": 10}}]
print("\n".join(json.dumps(e, ensure_ascii=False) for e in events))
