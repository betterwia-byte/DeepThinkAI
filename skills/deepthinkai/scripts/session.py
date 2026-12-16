"""What the user actually typed in a Claude Code session (AC3: the specification comes from user messages only).

Claude's answers, tool results, system reminders, hook context, task notifications, slash-command plumbing and
compaction summaries are excluded: none of them is the user's request.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, List, Sequence

_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
_PLUMBING = re.compile(r"^\s*(?:<task-notification>|<command-(?:name|message|args)>|<local-command-|"
                       r"\[Request interrupted|Caveat: The messages below)")
MIN_QUOTE_CHARS = 4


def _texts(content: Any) -> List[str]:
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            return []
        return [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
    return []


def user_messages(path: str) -> List[str]:
    out: List[str] = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if not isinstance(ev, dict) or ev.get("type") != "user" or ev.get("isMeta") or ev.get("isCompactSummary"):
                continue
            msg = ev.get("message")
            parts = [_REMINDER.sub("", t) for t in _texts(msg.get("content") if isinstance(msg, dict) else None)]
            text = re.sub(r"[ \t]+", " ", " ".join(p.strip() for p in parts if p.strip())).strip()
            if text and not _PLUMBING.match(text):
                out.append(text)
    return out


def _norm(text: str) -> str:
    text = text.lower().replace("’", "'").replace("‘", "'")
    text = re.sub(r"[«»“”\"`]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def quoted(quote: str, messages: Sequence[str]) -> bool:
    """True if `quote` appears verbatim (case, spacing and quote marks aside) in one of the user's messages."""
    q = _norm(quote)
    return len(q) >= MIN_QUOTE_CHARS and any(q in _norm(m) for m in messages)


def transcript_for(cwd: str) -> str:
    """Latest Claude Code transcript of this folder (same rule as the audit)."""
    import audit  # local import: audit pulls in heavier modules
    return audit.latest_session(os.path.realpath(cwd))
