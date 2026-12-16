"""One separate `claude -p` session per DeepThinkAI role (interpreter, explorer, deepen, challenger).

Isolation is not assumed: it is read from the child's own init event (tools exactly as requested, only built-in
plugins, no MCP server) and a mismatch stops the role (fail closed). The quota is read from the child's rate-limit
event: no measure, overage, or a window at or above DEEPTHINKAI_MAX_UTILIZATION (default 0.70) stops everything
after that call. Every call is archived (stream + meta) so that evidence can be checked against it later.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import private  # noqa: E402  (sibling module: the scripts folder is on sys.path)

MODEL = os.environ.get("DEEPTHINKAI_MODEL", "claude-sonnet-5-5")
DEFAULT_CAP = 0.70  # the person's ceiling (08/12): 70 % on the 5 h and 7 day windows


class RoleError(RuntimeError):
    pass


class IsolationError(RoleError):
    pass


class QuotaError(RoleError):
    pass


class CancelledError(RoleError):
    """The orchestrator no longer needs this call (early stop, person's STOP): the child was terminated."""


_RESERVE = threading.Lock()


def _reserve(calls_dir: str, role: str) -> str:
    """A unique archive name, safe when roles run in parallel threads (the n-th file in call order)."""
    private.ensure_ignored(calls_dir)
    with _RESERVE:
        _prune_shared(calls_dir)
        n = len(glob.glob(os.path.join(calls_dir, "*.jsonl"))) + 1
        while True:
            base = os.path.join(calls_dir, "%02d-%s" % (n, role))
            try:
                os.close(os.open(base + ".jsonl", os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return base
            except FileExistsError:
                n += 1


MAX_SHARED_ARCHIVES = 200


def _prune_shared(calls_dir: str) -> None:
    """.deepthinkai/calls is shared by the re-evaluation and the interpretation (analysis runs have their own folders,
    already bounded): only the newest archives are kept (audit 07/12: it grew without bound)."""
    if os.path.basename(os.path.normpath(calls_dir)) != "calls" or \
            os.path.basename(os.path.dirname(os.path.normpath(calls_dir))) != private.FOLDER:
        return
    logs = sorted(glob.glob(os.path.join(calls_dir, "*.jsonl")), key=lambda p: (os.path.getmtime(p), p))
    for old in logs[:max(0, len(logs) - (MAX_SHARED_ARCHIVES - 1))]:
        for path in glob.glob(old[:-len(".jsonl")] + ".*"):
            os.remove(path)


def _newest(paths: List[str]) -> str:
    """Highest version, compared as numbers (audit 07/12: a text sort put 2.1.9 after 2.1.337)."""
    def version(p: str) -> Tuple[int, ...]:
        m = re.search(r"claude-code-(\d+(?:\.\d+)*)", p)
        return tuple(int(x) for x in m.group(1).split(".")) if m else ()
    return max(paths, key=version)


def _pick_claude(on_path: Optional[str], editor_copies: List[str]) -> str:
    """The `claude` the person runs (PATH) first; otherwise the newest copy shipped with the VS Code extension."""
    if on_path:
        return on_path
    return _newest(editor_copies) if editor_copies else "claude"


def claude_bin() -> str:
    if os.environ.get("DEEPTHINKAI_CLAUDE_BIN"):
        return os.environ["DEEPTHINKAI_CLAUDE_BIN"]
    return _pick_claude(shutil.which("claude"), glob.glob(os.path.expanduser(
        "~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude")))


def extract_json(text: str) -> Any:
    """The JSON object in a model's answer. One known slip is repaired: the object closed one brace too early
    ('…}},"findings": […]}', live EXP-05-D run, 06/12): the stray brace is removed, at most 3 times, and the result
    must parse. Anything else raises ValueError (the caller retries once)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in model output")
    body = text[start:end + 1]
    for _ in range(4):
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            head = body[:exc.pos].rstrip()
            if not exc.msg.startswith("Extra data") or not head.endswith("}") or not body[exc.pos:].lstrip().startswith(","):
                raise ValueError(str(exc)) from exc
            body = head[:-1] + body[exc.pos:]
    raise ValueError("JSON object could not be repaired")


SANDBOX = json.dumps({"sandbox": {"enabled": True, "failIfUnavailable": True, "autoAllowBashIfSandboxed": True,
                                   "allowUnsandboxedCommands": False}})
# Child sessions work on a copy in the system's temporary folder: the person's home folder is off limits to their file
# tools (audit 07/12, Opus security: Read reached any absolute path, ~/.ssh included).
HOME_DENY = ["Read(~/**)", "Edit(~/**)", "Write(~/**)"]


def child_settings(tools: str) -> str:
    settings: Dict[str, Any] = {"permissions": {"deny": list(HOME_DENY)}}
    if "Bash" in tools.split(","):
        settings.update(json.loads(SANDBOX))  # commands confined by Claude Code's sandbox; checked on the init event
    return json.dumps(settings)


def _isolation_problem(init: Optional[Dict[str, Any]], tools: str) -> Optional[str]:
    if init is None:
        return "pas d'événement d'initialisation : isolation non vérifiable"
    if "Bash" in tools.split(",") and init.get("sandbox_enabled") is not True:
        return "Bash demandé sans bac à sable actif"
    want = sorted(t for t in tools.split(",") if t)
    got = sorted(init.get("tools") or [])
    if got != want:
        return "outils de la session %s au lieu de %s" % (got, want)
    foreign = [p.get("name") for p in init.get("plugins") or [] if p.get("path") != "builtin"]
    if foreign:
        return "plugins non intégrés chargés : %s" % ", ".join(map(str, foreign))
    if init.get("mcp_servers"):
        return "serveurs MCP chargés"
    return None


def _quota_problem(rate: Optional[Dict[str, Any]]) -> Optional[str]:
    if not rate:
        return "quota non mesuré : arrêt (on ne suppose pas qu'il en reste)"
    if rate.get("isUsingOverage"):
        return "dépassement payant en cours : arrêt"
    if rate.get("status") not in (None, "allowed", "allowed_warning"):
        return "limite atteinte (%s)" % rate.get("status")
    cap = float(os.environ.get("DEEPTHINKAI_MAX_UTILIZATION", DEFAULT_CAP))
    for name, win in (rate.get("unifiedWindows") or {}).items():
        used = win.get("utilization") if isinstance(win, dict) else None
        if isinstance(used, (int, float)) and used >= cap:
            return "fenêtre %s à %.0f %% (plafond %.0f %%)" % (name, used * 100, cap * 100)
    return None


def _parse(path: str) -> Dict[str, Any]:
    init, rate, result, actions, by_id = None, None, {}, [], {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("type")
            if kind == "system" and ev.get("subtype") == "init":
                init = ev
            elif kind == "rate_limit_event":
                rate = ev.get("rate_limit_info")
            elif kind == "result":
                result = ev
            content = (ev.get("message") or {}).get("content") if isinstance(ev.get("message"), dict) else None
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_use":
                    by_id[c.get("id")] = act = {"name": c.get("name"), "input": c.get("input") or {}, "output": "",
                                                "error": None}
                    actions.append(act)
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in by_id:
                    out = c.get("content")
                    text = out if isinstance(out, str) else "\n".join(
                        x.get("text", "") for x in out or [] if isinstance(x, dict))
                    by_id[c["tool_use_id"]].update(output=text, error=bool(c.get("is_error")))
    return {"init": init, "rate": rate, "result": result, "actions": actions}


def _wait(proc: "subprocess.Popen[bytes]", role: str, timeout: int, cancel: Optional[threading.Event]) -> None:
    deadline = time.time() + timeout
    while True:
        try:
            proc.wait(timeout=0.2)
            return
        except subprocess.TimeoutExpired:
            pass
        late = time.time() > deadline
        if late or (cancel is not None and cancel.is_set()):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            if late:
                raise RoleError("%s : délai dépassé (%d s)" % (role, timeout))
            raise CancelledError("%s : annulé (plus nécessaire)" % role)


def call(role: str, prompt: str, *, system: str, tools: str = "", max_turns: int = 6, calls_dir: str,
         cwd: str, timeout: int = 900, effort: Optional[str] = None, model: Optional[str] = None,
         cancel: Optional[threading.Event] = None) -> Dict[str, Any]:
    """One child session. effort: --effort level (None = Claude Code default). model: override of MODEL for this
    role. cancel: set it to terminate the child (the call is archived with "annulé" and CancelledError is raised)."""
    os.makedirs(calls_dir, exist_ok=True)
    base = _reserve(calls_dir, role)
    cmd = [claude_bin(), "-p", prompt, "--model", model or MODEL, "--restricted", "--strict-mcp-config",
           "--no-session-persistence", "--output-format", "stream-json", "--verbose",
           "--max-turns", str(max_turns), "--tools", tools, "--append-system-prompt", system]
    if effort:
        cmd += ["--effort", effort]
    if tools:
        cmd += ["--allowedTools", tools]
    cmd += ["--settings", child_settings(tools)]
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    t0 = time.time()
    stopped: Optional[RoleError] = None
    with open(base + ".prompt.json", "w", encoding="utf-8") as fh:  # what the session was given (audit, replay)
        json.dump({"role": role, "system": system, "prompt": prompt}, fh, ensure_ascii=False, indent=1)
    with open(base + ".jsonl", "w") as out, open(base + ".stderr", "w") as err:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=err, env=env)
        try:
            _wait(proc, role, timeout, cancel)
        except RoleError as exc:
            stopped = exc
    parsed = _parse(base + ".jsonl")
    res = parsed["result"]
    meta = {"role": role, "tools": tools, "exit": proc.returncode, "seconds": round(time.time() - t0, 1),
            "started": round(t0, 2), "effort": effort, "model": model or MODEL,
            "turns": res.get("num_turns"), "usage": res.get("usage"), "cost_usd_equivalent": res.get("total_cost_usd"),
            "rate_limit": parsed["rate"], "is_error": res.get("is_error")}
    if stopped:
        meta.update(stopped=str(stopped))
        with open(base + ".meta.json", "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=1, ensure_ascii=False)
        raise stopped
    iso = _isolation_problem(parsed["init"], tools)
    quota = _quota_problem(parsed["rate"])
    meta.update(isolation=iso or "vérifiée", quota=quota or "ok")
    with open(base + ".meta.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1, ensure_ascii=False)
    if iso:
        raise IsolationError("%s : %s" % (role, iso))
    if proc.returncode != 0 or not res:
        raise RoleError("%s : échec (code %s), voir %s.stderr" % (role, proc.returncode, base))
    if quota:
        raise QuotaError("%s : %s" % (role, quota))
    return {"text": res.get("result") or "", "transcript": base + ".jsonl", "meta": meta, "actions": parsed["actions"]}


def ask_json(role: str, prompt: str, **kw: Any) -> Dict[str, Any]:
    """Like call(), plus a parsed JSON answer; one retry on invalid JSON, then RoleError."""
    out = call(role, prompt, **kw)
    for attempt in (0, 1):
        try:
            return {**out, "data": extract_json(out["text"])}
        except ValueError:
            if attempt:
                break
            out = call(role, prompt + "\n\nYour previous answer was not a valid JSON object. Return ONLY the JSON object.", **kw)
    raise RoleError("%s : JSON invalide deux fois" % role)


def actions_of(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [a for r in results for a in r.get("actions") or []]
