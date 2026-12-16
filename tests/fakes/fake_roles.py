#!/usr/bin/env python3
"""Stand-in for `claude -p` (stream-json) for the in-plugin roles. Logs every call; answers from canned files.

The role is read from 'ROLE: <name>' in the system prompt. Answer: $FAKE_DIR/<role>.json (or <role>.<n>.json for the
n-th call of that role, 1-based). Env knobs: FAKE_PLUGINS (JSON list for the init event), FAKE_TOOLS (override the
tools reported), FAKE_RATE (JSON rate_limit_info), FAKE_NO_RATE=1, FAKE_SLEEP (seconds before answering), FAKE_TEXT_<ROLE> (raw text answer).
"""
import json
import os
import re
import sys
import time

args = sys.argv[1:]


def opt(name, default=""):
    return args[args.index(name) + 1] if name in args else default


prompt, system, tools = opt("-p"), opt("--append-system-prompt"), opt("--tools")
fake = os.environ["FAKE_DIR"]
m = re.search(r"ROLE: ([\w-]+)", system)
role = m.group(1) if m else "unknown"
log = os.path.join(fake, "calls.jsonl")
n = 1 + sum(1 for line in open(log) if json.loads(line)["role"] == role) if os.path.exists(log) else 1
with open(log, "a") as fh:
    fh.write(json.dumps({"role": role, "n": n, "prompt": prompt, "system": system, "tools": tools, "argv": args,
                         "cwd": os.getcwd()}, ensure_ascii=False) + "\n")

plugins = json.loads(os.environ.get("FAKE_PLUGINS", '[{"name": "cc-plugin-verbs", "path": "builtin"}]'))
reported = os.environ.get("FAKE_TOOLS", tools)
print(json.dumps({"type": "system", "subtype": "init", "tools": [t for t in reported.split(",") if t], "sandbox_enabled": os.environ.get("FAKE_NO_SANDBOX") is None and "--settings" in args,
                  "plugins": plugins, "mcp_servers": []}))
if not os.environ.get("FAKE_NO_RATE"):
    rate = json.loads(os.environ.get("FAKE_RATE", '{"status": "allowed", "unifiedWindows": '
                                     '{"five_hour": {"utilization": 0.1}, "seven_day": {"utilization": 0.5}}}'))
    print(json.dumps({"type": "rate_limit_event", "rate_limit_info": rate}))
text = os.environ.get("FAKE_TEXT_" + role.upper().replace("-", "_"))
if text is None:
    for name in ("%s.%d.json" % (role, n), "%s.json" % role):
        path = os.path.join(fake, name)
        if os.path.exists(path):
            text = open(path, encoding="utf-8").read()
            break
    else:
        text = "{}"
time.sleep(float(os.environ.get("FAKE_SLEEP", "0")))
for line in os.environ.get("FAKE_TOOL_EVENTS_" + role.upper().replace("-", "_"), "").split("\n"):
    if line.strip():
        print(line)
print(json.dumps({"type": "result", "subtype": "success", "result": text, "num_turns": 1, "is_error": False,
                  "total_cost_usd": 0.0, "usage": {"input_tokens": 1, "output_tokens": 1}}))
