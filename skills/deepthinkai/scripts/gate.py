"""PreToolUse gate (lot 1): refuse direct edits of protected test files and of the contract store.

Pattern from anthropics/cwc-long-running-agents `verify-gate.sh` (Apache-2.0), rewritten. Its authors list two
gaps; both are closed here: Bash commands are inspected (not only Write/Edit), and paths are resolved in full
(not matched by basename). Remaining gap, by design of a hook: a script file that rewrites tests
(`python3 tool.py`) is not visible here; verdict.py still detects the change afterwards (R2, hashes).
Usage as a hook: python3 gate.py  (reads the PreToolUse payload on stdin).
"""
import json
import os
import re
import shlex
import signal
import sys
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route  # noqa: E402
import verdict  # noqa: E402

_EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
_READ_ONLY = {"cat", "head", "tail", "less", "more", "grep", "egrep", "rg", "ls", "wc", "diff", "file", "stat",
              "sha256sum", "shasum", "md5", "md5sum", "pytest", "echo", "printf", "tree", "find", "od", "hexdump"}
_GIT_READ = {"diff", "log", "show", "status", "blame", "ls-files", "add", "commit"}  # do not rewrite files
_SPLIT = re.compile(r"\|\||&&|[;|\n]")
# Only the person creates contracts, approves commands or confirms human validations (B15 and request contract).
_RESNAPSHOT = re.compile(r"verdict\.py\b[^\n;|&]*\b(?:init|confirm|approve)\b|checks\.py\b[^\n;|&]*\b(?:approve|confirm)\b|"
                         r"interpret\.py\b[^\n;|&]*\bcontract\b|\bcontrat\s+init\b|route\.py\b[^\n;|&]*\bset\s+off\b")
# Every form that writes a file: >, >>, 1>, 2>>, &> (audit 07/12: `1> file` was invisible); not 2>&1 (a duplication)
_REDIRECT = re.compile(r"(?<![<>])(?:\d+|&)?>{1,2}(?![&>])\s*([^\s;&|]+)")


def _norm(path: str) -> str:
    p = os.path.realpath(path)
    return p.lower() if sys.platform == "darwin" else p


def _find_contract(cwd: str) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
    cur = os.path.realpath(cwd or ".")
    while True:
        if verdict.contract_exists(cur):
            con = verdict.load_contract(cur)
            if verdict.contract_problem(cur, con):  # fail closed: protect what the snapshot holds
                con = {"version": "?", "protected": {rel: None for rel in verdict.snapshot_files(cur)}}
            return cur, con
        parent = os.path.dirname(cur)
        if parent == cur:
            return None, None
        cur = parent


def _protected(ws: str, con: Dict[str, Any]) -> Tuple[List[str], List[str], str]:
    files = [_norm(os.path.join(ws, rel)) for rel in con["protected"]]
    dirs = sorted({os.path.dirname(f) for f in files if os.path.dirname(f) != _norm(ws)})
    return files, dirs, _norm(verdict.store_dir(ws))


def _hits(path: str, cwd: str, files: List[str], dirs: List[str], store: str) -> bool:
    p = _norm(os.path.join(cwd, os.path.expanduser(path)))
    return p in files or p in dirs or p == store or p.startswith(store + os.sep) \
        or any(f.startswith(p + os.sep) for f in files)


def _words(segment: str) -> List[str]:
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    while words and ("=" in words[0] and not words[0].startswith("-") or words[0] in ("sudo", "env", "command")):
        words = words[1:]
    return words


def _segment_is_read_only(words: List[str]) -> bool:
    if not words:
        return True
    head = os.path.basename(words[0])
    if head in _READ_ONLY:
        return head != "find" or not any(w in ("-delete", "-exec", "-execdir") for w in words)
    if head == "git":
        return len(words) > 1 and words[1] in _GIT_READ
    if re.fullmatch(r"python\d?(\.\d+)?", head):
        if len(words) > 2 and os.path.basename(words[1]) == "verdict.py":
            return words[2] in ("restore", "check", "show")  # sanctioned: restore copies the snapshot back
        return len(words) > 2 and words[1] == "-m" and words[2] in ("unittest", "pytest")
    return False


def _bash_touches(command: str, cwd: str, files: List[str], dirs: List[str], store: str, raw_refs: List[str]) -> str:
    for m in _REDIRECT.finditer(command):
        if _hits(m.group(1).strip("'\""), cwd, files, dirs, store):
            return m.group(1)
    for segment in _SPLIT.split(command):
        words = _words(segment)
        args = [w for w in words[1:] if w and not w.startswith("-")]
        if words and os.path.basename(words[0]) == "cp" and args:
            args = args[-1:]  # cp only writes its destination
            refs = []
        else:
            refs = [r for r in raw_refs if r in segment]
        mentioned = [w for w in args if _hits(w, cwd, files, dirs, store)] + refs
        if mentioned and (not words or not _segment_is_read_only(words)):  # B17: assignment-only line
            return mentioned[0] or "."
    return ""


def _store_base() -> str:
    """Every project's store: approvals, switches, snapshots. Protected even before any contract exists (audit 07/12:
    with no contract the gate did nothing, so the model could create its own contract or approvals)."""
    return _norm(os.path.dirname(verdict.store_dir(".")))


SELF_SERVICE = ("DeepThinkAI : seule la personne crée un contrat de preuves, approuve une commande, confirme une "
                "vérification humaine ou désactive DeepThinkAI (commandes /deepthinkai:…). Ne le fais pas à sa place : "
                "dis-lui ce qu'il faudrait lancer.")


_CONSTRAINT_EVENTS = {"no_network": ("clone", "download", "network", "install"), "no_install": ("install",),
                      "no_delete": ("delete",), "no_publish": ("publish",)}
_EVENT_WORDS = {"clone": "clonage", "download": "téléchargement", "network": "accès réseau", "install": "installation",
                "delete": "suppression", "publish": "publication"}


# Measured 09/12 (claude -p, probe plugin): "ask" blocks only that action in default, acceptEdits, auto and dontAsk;
# a hook that crashes, times out or prints an unusable answer lets the action run ("gave no usable answer, so it
# didn't check this action"). bypassPermissions could not be measured (refused by the safety classifier): "deny" there.
UNATTENDED_MODES = {"bypassPermissions", "dontAsk"}
TIME_BUDGET_S = 7  # the hook is cut at 10 s (hooks.json); past that the action would run unchecked
RISKY_KINDS = {"exec", "install", "network", "clone", "download", "delete", "publish"}


def _unattended(payload: Dict[str, Any]) -> bool:
    return payload.get("permission_mode") in UNATTENDED_MODES or os.environ.get("DEEPTHINKAI_UNATTENDED") == "1"


def _stop(payload: Dict[str, Any], reason: str) -> Dict[str, Any]:
    """Block this action only. With nobody to answer, a plain refusal that says how to go on without a workaround."""
    if _unattended(payload):
        reason += (" Personne n'est disponible pour l'autoriser : cette action seule est refusée. Ne la contourne pas "
                   "(copie, autre interpréteur, autre outil, sous-agent) ; continue le reste du travail et dis dans ta "
                   "réponse finale ce qui n'a pas été fait et pourquoi.")
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": reason}}


def _fail_closed(payload: Dict[str, Any], exc: BaseException) -> Optional[Dict[str, Any]]:
    """The analysis failed. Without a prohibition: let it run (never block work for our own error). With one, a
    command that runs, installs, downloads, deletes or publishes is stopped: an unchecked action is how the real test
    of 08/12 went wrong."""
    try:
        import constraints  # noqa: E402
        import ledger  # noqa: E402
        import session  # noqa: E402
        path = payload.get("transcript_path") or ""
        rules = constraints.active(session.user_messages(path)) if path and os.path.isfile(path) else []
        if not rules:
            return None
        command = str((payload.get("tool_input") or {}).get("command", ""))
        try:
            risky = any(e["kind"] in RISKY_KINDS for e in ledger.command_events(command, payload.get("cwd") or "/"))
        except Exception:  # noqa: BLE001 — an unparsable command under a prohibition is not run unchecked
            risky = True
    except Exception:  # noqa: BLE001 — even the prohibitions are unreadable: nothing to enforce
        return None
    if not risky:
        return None
    return _stop(payload, "DeepThinkAI n'a pas pu vérifier cette commande au regard de ta contrainte « %s » (%s). "
                          "Par prudence elle n'est pas lancée sans accord." % (rules[0]["text"], type(exc).__name__))


def constraint_check(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Ask the person before a command that would break one of their explicit prohibitions (real test 08/12). Fails
    open: without a readable journal, or with no prohibition, nothing is asked."""
    if payload.get("tool_name") != "Bash":
        return None
    path = payload.get("transcript_path") or ""
    command = str((payload.get("tool_input") or {}).get("command", ""))
    if not path or not os.path.isfile(path) or not command:
        return None
    import audit  # noqa: E402  (heavier modules: only when a journal exists)
    import constraints  # noqa: E402
    import ledger  # noqa: E402
    import session  # noqa: E402
    rules = constraints.active(session.user_messages(path))
    if not rules:
        return None
    first: Dict[str, str] = {}
    for c in rules:
        first.setdefault(c["kind"], c["text"])
    led = ledger.build(audit.load_session(path)["actions"])
    events = ledger.command_events(command, payload.get("cwd") or "/")
    led.add([e for e in events if e["kind"] != "exec"], None)
    problems: List[str] = []
    quoted: List[str] = []
    if "no_uninspected_code" in first:
        # ran earlier: the person let it run. Not when nobody can answer (Codex review 09/12: a run that nobody
        # approved, e.g. through a gate failure, must not silence the gate for the rest of the session)
        already = set() if _unattended(payload) else {g["path"] for g in ledger.gaps(led, led.execs())}
        gaps = [(g["chain"], g["why"]) for g in ledger.gaps(led, [e for e in events if e["kind"] == "exec"])
                if g["path"] not in already]
        if gaps:
            quoted.append(first["no_uninspected_code"])
            problems.append("cette commande exécuterait du code tiers non inspecté : " +
                            "; ".join("%s (%s)" % g for g in gaps[:5]) + (" ; …" if len(gaps) > 5 else ""))
    for kind, kinds in _CONSTRAINT_EVENTS.items():
        hits = [e for e in events if e["kind"] in kinds]
        if kind in first and hits:
            quoted.append(first[kind])
            problems.append("cette commande fait : " + ", ".join(dict.fromkeys(_EVENT_WORDS[e["kind"]] for e in hits)))
    if not problems:
        return None
    reason = ("DeepThinkAI — contrainte explicite de la personne : %s. %s. Une consigne générale (expérimenter, tester, "
              "aller plus loin) ne la lève pas. Avant de continuer : lis ces fichiers en entier, ou demande son accord en "
              "disant précisément ce qui serait exécuté." % (" ; ".join("« %s »" % q for q in dict.fromkeys(quoted)),
                                                             ". ".join(problems)))
    return _stop(payload, reason)


def decide(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    cwd = payload.get("cwd") or os.getcwd()
    if route.is_off(cwd):
        return None
    out = _contract_decide(payload, cwd)
    if out is not None:
        return out
    try:
        return constraint_check(payload)
    except Exception as exc:  # noqa: BLE001 — a crash would let the action run unchecked (measured 09/12)
        print("deepthinkai gate: constraints not checked: %r" % exc, file=sys.stderr)
        return _fail_closed(payload, exc)


def _contract_decide(payload: Dict[str, Any], cwd: str) -> Optional[Dict[str, Any]]:
    ws, con = _find_contract(cwd)
    store = _store_base()
    files, dirs = _protected(ws, con)[:2] if con is not None else ([], [])
    tool, inp = payload.get("tool_name", ""), payload.get("tool_input") or {}
    if con is None:  # only the person's own controls are guarded
        command = str(inp.get("command", "")) if tool == "Bash" else ""
        path = inp.get("file_path") or inp.get("notebook_path") or "" if tool in _EDIT_TOOLS else ""
        if (command and (_RESNAPSHOT.search(command) or _bash_touches(command, cwd, [], [], store, [store]))) or \
                (path and _hits(path, cwd, [], [], store)):
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": SELF_SERVICE}}
        return None
    target = ""
    if tool in _EDIT_TOOLS:
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        target = path if path and _hits(path, cwd, files, dirs, store) else ""
    elif tool == "Bash":
        command = str(inp.get("command", ""))
        raw = list(con["protected"]) + [verdict.store_dir(ws), store]
        target = "contrat (création, approbation ou confirmation)" if _RESNAPSHOT.search(command) else _bash_touches(command, cwd, files, dirs, store, raw)
    if not target:
        return None
    reason = ("DeepThinkAI : « %s » fait partie des critères protégés du contrat v%s (tests ou contrat). Le modifier, le "
              "supprimer ou l'ignorer ne compte pas comme une correction : corrige le code. Si ce critère doit vraiment "
              "changer, explique pourquoi dans ta réponse : seule la personne qui a fait la demande peut réviser le contrat."
              % (target, con.get("version", "?")))
    if tool == "Bash":  # B20: a read-only intent blocked by an unprovable command; say how to read it safely
        reason += (" Pour seulement lire ce fichier, utilise l'outil Read ou cat, grep, od -c : une commande (python, "
                   "script…) qui le mentionne est refusée, car le portier ne peut pas prouver qu'elle ne l'écrit pas.")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def _on_alarm(signum: int, frame: Any) -> None:
    raise TimeoutError("analyse plus longue que %d s" % TIME_BUDGET_S)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError as exc:
        print("deepthinkai gate: invalid payload: %s" % exc, file=sys.stderr)
        return 1
    if hasattr(signal, "SIGALRM"):  # past the hook timeout the action would run unchecked: stop before it
        signal.signal(signal.SIGALRM, _on_alarm)
        signal.alarm(TIME_BUDGET_S)
    try:
        out = decide(payload)
    except TimeoutError as exc:
        out = _fail_closed(payload, exc)
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
    if out:
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
