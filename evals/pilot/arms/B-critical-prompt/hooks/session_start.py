"""Inject prompt.md as session context. No network, no writes."""
import json
import os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(root, "prompt.md"), encoding="utf-8") as fh:
    text = fh.read()
print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))
