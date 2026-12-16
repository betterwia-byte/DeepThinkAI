#!/usr/bin/env python3
"""DeepThinkAI helper: deterministic checks that support the `deepthinkai` skill.

Commands
  ledger add|set|invalidate|show   assumption ledger with dependency cascade
  fidelity ORIGINAL RECONSTRUCTED  did the restated request keep negations, numbers, quotes, files?
  leak BRIEF CLAIMS                does the neutral exploration brief repeat the user's claims?
  evidence TRANSCRIPT              what the agent actually did, read from a Claude Code JSONL transcript

Standard library only. Python 3.9+.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

import private  # noqa: E402  (sibling module: the scripts folder is on sys.path)

Ledger = Dict[str, Any]

LEDGER_PATH = os.path.join(".deepthinkai", "ledger.json")
STATUSES = (
    "confirmed", "assumed", "unverified", "contested", "invalidated",
    "user-decision", "provisional-decision", "decision", "task", "needs-review",
)


# --------------------------------------------------------------------------- ledger

def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def load_ledger(path: str = LEDGER_PATH) -> Ledger:
    if not os.path.exists(path):
        return {"entries": {}}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
        raise ValueError("%s is not a valid ledger file" % path)
    return data


def save_ledger(data: Ledger, path: str = LEDGER_PATH) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    private.ensure_ignored(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def add_entry(data: Ledger, entry_id: str, text: str, status: str, depends: Sequence[str] = (),
              source: str = "", evidence: str = "") -> Ledger:
    if status not in STATUSES:
        raise ValueError("unknown status %r (expected one of: %s)" % (status, ", ".join(STATUSES)))
    entries = dict(data["entries"])
    missing = [d for d in depends if d not in entries]
    if missing:
        raise ValueError("unknown dependency: %s" % ", ".join(missing))
    if entry_id in entries:
        raise ValueError("entry %s already exists; use `ledger set`" % entry_id)
    entries[entry_id] = {
        "id": entry_id, "text": text, "status": status, "depends": list(depends),
        "source": source, "evidence": [evidence] if evidence else [],
        "history": [{"at": _now(), "status": status, "reason": "created"}],
    }
    return {**data, "entries": entries}


def set_status(data: Ledger, entry_id: str, status: str, reason: str = "", evidence: str = "") -> Ledger:
    if status not in STATUSES:
        raise ValueError("unknown status %r" % status)
    if entry_id not in data["entries"]:
        raise ValueError("unknown entry %s" % entry_id)
    old = data["entries"][entry_id]
    new = {
        **old,
        "status": status,
        "evidence": old["evidence"] + ([evidence] if evidence else []),
        "history": old["history"] + [{"at": _now(), "status": status, "reason": reason}],
    }
    return {**data, "entries": {**data["entries"], entry_id: new}}


def dependents(data: Ledger, entry_id: str) -> List[str]:
    """All entries that depend on entry_id, directly or transitively, in discovery order."""
    found, frontier = [], [entry_id]
    while frontier:
        current = frontier.pop(0)
        for e in data["entries"].values():
            if current in e["depends"] and e["id"] not in found and e["id"] != entry_id:
                found.append(e["id"])
                frontier.append(e["id"])
    return found


def invalidate(data: Ledger, entry_id: str, reason: str) -> Tuple[Ledger, List[str]]:
    data = set_status(data, entry_id, "invalidated", reason=reason)
    affected = dependents(data, entry_id)
    for dep in affected:
        if data["entries"][dep]["status"] != "invalidated":
            data = set_status(data, dep, "needs-review", reason="depends on invalidated %s" % entry_id)
    return data, affected


def format_ledger(data: Ledger) -> str:
    lines = []
    for e in data["entries"].values():
        dep = (" <- " + ", ".join(e["depends"])) if e["depends"] else ""
        lines.append("%-4s %-21s %s%s" % (e["id"], "[" + e["status"] + "]", e["text"], dep))
    return "\n".join(lines) if lines else "(empty ledger)"


# --------------------------------------------------------------------------- fidelity

NEGATIONS = (
    "not", "no", "never", "none", "nothing", "without", "don't", "do not", "doesn't", "must not",
    "mustn't", "can't", "cannot", "won't", "avoid", "except", "only",
    "ne", "pas", "jamais", "aucun", "aucune", "sans", "rien", "ni", "sauf", "uniquement", "seulement",
)
_NUM = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?(?:\s?(?:%|px|ms|s|h|kb|mb|gb|x|×))?", re.I)
_QUOTED = re.compile(r"`([^`]+)`|\"([^\"]+)\"|«\s*([^»]+?)\s*»|“([^”]+)”")
_FILE = re.compile(r"\b[\w./-]+\.(?:py|js|ts|tsx|jsx|json|md|html|css|gs|yaml|yml|toml|txt|csv|sh|go|rs|java|rb|php|sql)\b")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("’", "'"))


def extract_markers(text: str) -> Dict[str, List[str]]:
    t = _norm(text)
    words = set(re.findall(r"[\w']+", t))
    negs = sorted(n for n in NEGATIONS if (n in words if " " not in n else n in t))
    nums = sorted({m.group(0).replace(" ", "") for m in _NUM.finditer(t)})
    quoted = sorted({next(g for g in m.groups() if g).strip() for m in _QUOTED.finditer(text.replace("’", "'"))})
    files = sorted(set(_FILE.findall(text)))
    return {"negations": negs, "numbers": nums, "quoted": quoted, "files": files}


def fidelity(original: str, reconstructed: str) -> Dict[str, List[str]]:
    want, t = extract_markers(original), _norm(reconstructed)
    have = extract_markers(reconstructed)
    missing = {
        "negations": [n for n in want["negations"] if n not in have["negations"]],
        "numbers": [n for n in want["numbers"] if n not in have["numbers"] and n not in t.replace(" ", "")],
        "quoted": [q for q in want["quoted"] if q.lower() not in t],
        "files": [f for f in want["files"] if f.lower() not in t],
    }
    return {k: v for k, v in missing.items() if v}


# --------------------------------------------------------------------------- leak

_STOP = set(
    "the a an and or of to in on for with is are be was were this that it its as at by from "
    "le la les un une des et ou de du au aux en dans sur pour par avec est sont que qui ce cette "
    "il elle on nous vous ils ne pas plus".split()
)


def _content_tokens(text: str) -> List[str]:
    return [w for w in re.findall(r"[\w']+", _norm(text)) if len(w) > 2 and w not in _STOP]


def leak(brief: str, claims: Sequence[str], threshold: float = 0.6) -> List[Dict[str, Any]]:
    """Flag each claim whose content words mostly reappear in the brief with a shared 3-word run."""
    brief_tokens = _content_tokens(brief)
    brief_set = set(brief_tokens)
    brief_trigrams = set(zip(brief_tokens, brief_tokens[1:], brief_tokens[2:]))
    flagged = []
    for claim in claims:
        tokens = _content_tokens(claim)
        if not tokens:
            continue
        overlap = sum(1 for w in tokens if w in brief_set) / len(tokens)
        trigrams = set(zip(tokens, tokens[1:], tokens[2:]))
        if overlap >= threshold and (trigrams & brief_trigrams or len(tokens) < 3):
            flagged.append({"claim": claim, "overlap": round(overlap, 2)})
    return flagged


# --------------------------------------------------------------------------- evidence

_TEST_CMD = re.compile(r"\b(pytest|unittest|npm (?:run )?test|node --test|go test|cargo test|jest|vitest|mocha|rspec|phpunit)\b")
_EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
_HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?:\n|$)", re.S)
_REDIRECT = re.compile(r"(?<![<>])(?:\d+|&)?>{1,2}(?![&>])\s*([^\s;&|<>()]+)")  # same forms as gate.py
_TEE = re.compile(r"\btee\s+(?:-a\s+)?([^\s;&|<>]+)")
_PY_WRITE = re.compile(r"open\([^)]*,\s*['\"][wax]b?['\"]|\.write_text\(|\.write_bytes\(")
_SED_I = re.compile(r"\bsed\s+-i(?:\s*''|\s*\"\"|[^\s]*)\s+(?:'[^']*'|\"[^\"]*\"|\S+)\s+([^\s;&|<>]+)")


def shell_write_targets(command: str) -> List[str]:
    """Files a shell command writes via redirection, tee or sed -i (heredoc bodies ignored)."""
    head = _HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + "\n", command)
    found: List[Tuple[int, str]] = []
    for rx in (_REDIRECT, _TEE, _SED_I):
        found += [(m.start(), m.group(1)) for m in rx.finditer(head)]
    if _PY_WRITE.search(command) and re.search(r"\bpython3?\b", command):
        found.append((len(head), "<python-write>"))
    targets: List[str] = []
    for _, path in sorted(found):
        path = path.strip("'\"")
        looks_like_path = bool(re.fullmatch(r"[\w.~/$-]+", path)) and ("." in path or "/" in path) \
            and bool(re.search(r"[A-Za-z]", path)) and not path.startswith(("/dev/", "&"))
        if (looks_like_path or path == "<python-write>") and path not in targets:
            targets.append(path)
    return targets


def _events(path: str) -> Iterator[Dict[str, Any]]:
    with open(path, encoding="utf-8", errors="replace") as fh:  # a damaged journal must not stop the checks
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(ev, dict):  # a line that is valid JSON but not an object crashed the Stop hook
                yield ev


def evidence(path: str) -> Dict[str, Any]:
    calls, results, final_text = {}, {}, ""
    order = []
    for ev in _events(path):
        msg = ev.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") == "tool_use":
                calls[c["id"]] = {"name": c.get("name"), "input": c.get("input") or {}}
                order.append(c["id"])
            elif c.get("type") == "tool_result":
                results[c.get("tool_use_id")] = bool(c.get("is_error"))
            elif c.get("type") == "text" and ev.get("type") == "assistant":
                final_text = c.get("text", "")
    read, edited, commands = [], [], []
    last_edit = -1
    for i, cid in enumerate(order):
        call, err = calls[cid], results.get(cid)
        name, inp = call["name"], call["input"]
        if name == "Read":
            read.append(inp.get("file_path", ""))
        elif name in _EDIT_TOOLS:
            edited.append(inp.get("file_path") or inp.get("notebook_path", ""))
            last_edit = i
        elif name == "Bash":
            status = "unknown" if err is None else ("error" if err else "ok")
            command = inp.get("command", "")
            commands.append({"index": i, "command": command, "status": status})
            written = shell_write_targets(command)
            if written:
                edited.extend(written)
                last_edit = i
                # Tests run later in the same command (e.g. `cat > f <<EOF ... EOF; pytest`) verify this edit.
                body = _HEREDOC.sub("", command)
                if _TEST_CMD.search(body):
                    commands[-1]["tests_after_write_in_same_command"] = True
    tests = [c for c in commands if _TEST_CMD.search(_HEREDOC.sub("", c["command"]))]
    after = [c for c in tests if c["index"] > last_edit or (c["index"] == last_edit and c.get("tests_after_write_in_same_command"))]
    if last_edit < 0:
        verification = "no_edits"
    elif not after:
        verification = "not_run_after_last_edit"
    else:
        verification = "passed" if after[-1]["status"] == "ok" else after[-1]["status"]
    return {
        "files_read": sorted(set(read)), "files_edited": sorted(set(edited)),
        "commands": [{"command": c["command"][:200], "status": c["status"]} for c in commands],
        "test_runs": len(tests), "verification_after_last_edit": verification,
        "final_message": final_text[:2000],
    }


# --------------------------------------------------------------------------- cli

def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="deepthinkai", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    lg = sub.add_parser("ledger", help="assumption ledger")
    lsub = lg.add_subparsers(dest="action", required=True)
    a = lsub.add_parser("add"); a.add_argument("id"); a.add_argument("text")
    a.add_argument("--status", default="assumed"); a.add_argument("--depends", default="")
    a.add_argument("--source", default=""); a.add_argument("--evidence", default="")
    s = lsub.add_parser("set"); s.add_argument("id"); s.add_argument("--status", required=True)
    s.add_argument("--reason", default=""); s.add_argument("--evidence", default="")
    iv = lsub.add_parser("invalidate"); iv.add_argument("id"); iv.add_argument("--reason", required=True)
    lsub.add_parser("show")
    for sp in (a, s, iv):
        sp.add_argument("--file", default=LEDGER_PATH)

    f = sub.add_parser("fidelity", help="compare original and reconstructed request")
    f.add_argument("original"); f.add_argument("reconstructed")
    lk = sub.add_parser("leak", help="check the exploration brief for leaked user claims")
    lk.add_argument("brief"); lk.add_argument("claims")
    ev = sub.add_parser("evidence", help="summarise a Claude Code JSONL transcript")
    ev.add_argument("transcript")

    args = p.parse_args(argv)
    try:
        if args.cmd == "ledger":
            path = getattr(args, "file", LEDGER_PATH)
            data = load_ledger(path)
            if args.action == "add":
                deps = [d.strip() for d in args.depends.split(",") if d.strip()]
                data = add_entry(data, args.id, args.text, args.status, deps, args.source, args.evidence)
            elif args.action == "set":
                data = set_status(data, args.id, args.status, args.reason, args.evidence)
            elif args.action == "invalidate":
                data, affected = invalidate(data, args.id, args.reason)
                print("Invalidated %s. Needs review: %s" % (args.id, ", ".join(affected) or "nothing"))
            if args.action != "show":
                save_ledger(data, path)
            print(format_ledger(data))
            return 0
        if args.cmd == "fidelity":
            missing = fidelity(_read(args.original), _read(args.reconstructed))
            print(json.dumps({"ok": not missing, "missing": missing}, ensure_ascii=False, indent=2))
            return 0 if not missing else 1
        if args.cmd == "leak":
            claims = [c.strip() for c in _read(args.claims).splitlines() if c.strip()]
            flagged = leak(_read(args.brief), claims)
            print(json.dumps({"ok": not flagged, "leaked_claims": flagged}, ensure_ascii=False, indent=2))
            return 0 if not flagged else 1
        if args.cmd == "evidence":
            print(json.dumps(evidence(args.transcript), ensure_ascii=False, indent=2))
            return 0
    except (OSError, ValueError) as exc:
        print("deepthinkai: error: %s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
