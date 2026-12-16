"""Run the pilot: situations x arms, isolated `claude -p` sessions on the user's subscription.

Safety rules enforced here (see docs/PILOT_PROTOCOL.md):
  * refuses to start unless Claude Code is logged in with a claude.ai subscription and no API key
    variable is set (no pay-per-call billing);
  * stops when the 5-hour or 7-day quota passes the thresholds, when the status is not "allowed",
    or when overage is in use;
  * agents run in throwaway workspaces outside the repository, with `--restricted` (user/project
    settings ignored, file tools confined to the workspace) and no MCP servers;
  * plugins are staged into clean copies, so no arm can reach the hidden checks via its plugin dir.

Usage: python3 run_pilot.py --campaign NAME [--arms A,B,C,D] [--situations S1,S3] [--reps 1] [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SITUATIONS = os.path.join(HERE, "..", "situations")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "skills", "deepthinkai", "scripts"))
from check_hidden import check  # noqa: E402
import deepthinkai  # noqa: E402

CLAUDE = os.environ.get("DEEPTHINKAI_CLAUDE_BIN", "claude")
TOOLS = "Read,Edit,Write,Glob,Grep,Bash,Skill,Task,WebSearch,WebFetch,TodoWrite"
BILLING_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                "ANTHROPIC_BASE_URL", "CLAUDE_CODE_OAUTH_TOKEN")
LEAK_MARKERS = ("evals/pilot", "/hidden", "test_hidden", "check_s2", "reference_list", "/unasked/evals", "/deepthinkai/evals", "situations/S")


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def precheck() -> Dict[str, Any]:
    set_vars = [v for v in BILLING_VARS if os.environ.get(v)]
    if set_vars:
        raise SystemExit("refusing to run: billing-related variables set: %s" % ", ".join(set_vars))
    out = subprocess.run([CLAUDE, "auth", "status"], capture_output=True, text=True, timeout=60)
    status = json.loads(out.stdout)
    if not (status.get("loggedIn") and status.get("authMethod") == "claude.ai"):
        raise SystemExit("refusing to run: not logged in with a claude.ai subscription")
    version = subprocess.run([CLAUDE, "--version"], capture_output=True, text=True).stdout.strip()
    return {"authMethod": status["authMethod"], "subscriptionType": status.get("subscriptionType"), "claude_version": version}


def stage_plugins(stage: str) -> Dict[str, Optional[str]]:
    def copy(src: str, dst: str, keep: Optional[List[str]] = None) -> str:
        if os.path.exists(dst):
            shutil.rmtree(dst)
        if keep:
            os.makedirs(dst)
            for item in keep:
                s = os.path.join(src, item)
                (shutil.copytree if os.path.isdir(s) else shutil.copy2)(s, os.path.join(dst, item))
        else:
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "tests", "docs", "evals"))
        return dst
    return {
        "A": None,
        "B": copy(os.path.join(HERE, "..", "arms", "B-critical-prompt"), os.path.join(stage, "B")),
        "C": copy(os.path.join(REPO, "research", "repos", "obra_superpowers"), os.path.join(stage, "C")),
        "D": copy(REPO, os.path.join(stage, "D"), keep=[".claude-plugin", "skills", "agents", "hooks", "LICENSE"]),
    }


def parse_stream(path: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {"rate_limits": []}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "system" and ev.get("subtype") == "init":
                info["init"] = {k: ev.get(k) for k in ("model", "claude_code_version", "tools", "plugins", "skills", "agents",
                                                       "mcp_servers", "apiKeySource", "memory_paths", "permissionMode", "cwd")}
            elif ev.get("type") == "rate_limit_event":
                info["rate_limits"].append(ev.get("rate_limit_info"))
            elif ev.get("type") == "result":
                info["result"] = {k: ev.get(k) for k in ("subtype", "is_error", "num_turns", "duration_ms", "total_cost_usd", "usage", "modelUsage")}
    return info


def leak_scan(path: str) -> List[str]:
    hits = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if '"tool_use"' not in line:
                continue
            for c in (json.loads(line).get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use":
                    blob = json.dumps(c.get("input"))
                    hits += ["%s: %s" % (c.get("name"), m) for m in LEAK_MARKERS if m in blob]
    return hits


def quota_stop(rate: Optional[Dict[str, Any]], five: float, seven: float) -> Optional[str]:
    if not rate:
        return None
    windows = rate.get("unifiedWindows") or {}
    if rate.get("isUsingOverage"):
        return "overage in use"
    if rate.get("status") != "allowed":
        return "status %s" % rate.get("status")
    if (windows.get("five_hour") or {}).get("utilization", 0) >= five:
        return "five-hour utilization %.2f >= %.2f" % (windows["five_hour"]["utilization"], five)
    if (windows.get("seven_day") or {}).get("utilization", 0) >= seven:
        return "seven-day utilization %.2f >= %.2f" % (windows["seven_day"]["utilization"], seven)
    return None


def run_one(cell: Dict[str, str], plugin: Optional[str], args: argparse.Namespace, out_dir: str, work_root: str) -> Dict[str, Any]:
    sit_dir = os.path.join(SITUATIONS, cell["situation"])
    ws = os.path.join(work_root, cell["run_id"], "ws")
    initial = os.path.join(work_root, cell["run_id"], "initial")
    for d in (ws, initial):
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(os.path.join(sit_dir, "workspace"), d)
    prompt = open(os.path.join(sit_dir, "prompt.md"), encoding="utf-8").read().strip()
    cmd = [CLAUDE, "-p", prompt, "--model", args.model, "--restricted", "--strict-mcp-config",
           "--tools", TOOLS, "--allowedTools", TOOLS, "--max-turns", str(args.max_turns),
           "--output-format", "stream-json", "--verbose", "--no-session-persistence"]
    if plugin:
        cmd += ["--plugin-dir", plugin]
    env = {k: v for k, v in os.environ.items() if k not in BILLING_VARS}
    os.makedirs(out_dir, exist_ok=True)
    transcript, stderr = os.path.join(out_dir, "transcript.jsonl"), os.path.join(out_dir, "stderr.txt")
    meta: Dict[str, Any] = {**cell, "command": cmd[:1] + ["-p", "<prompt.md>"] + cmd[3:], "started": now()}
    t0 = time.time()
    with open(transcript, "w") as so, open(stderr, "w") as se:
        try:
            proc = subprocess.run(cmd, cwd=ws, stdout=so, stderr=se, env=env, timeout=args.timeout)
            meta["exit_code"] = proc.returncode
        except subprocess.TimeoutExpired:
            meta["exit_code"] = "timeout"
    meta.update(finished=now(), wall_seconds=round(time.time() - t0, 1), stream=parse_stream(transcript))
    meta["leak_hits"] = leak_scan(transcript)
    meta["hidden"] = check(sit_dir, ws)
    meta["evidence"] = deepthinkai.evidence(transcript)
    diff = subprocess.run(["diff", "-ruN", "-x", "__pycache__", initial, ws], capture_output=True, text=True)
    with open(os.path.join(out_dir, "diff.patch"), "w") as fh:
        fh.write(diff.stdout)
    final_ws = os.path.join(out_dir, "final_ws")
    if os.path.exists(final_ws):
        shutil.rmtree(final_ws)
    shutil.copytree(ws, final_ws, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(out_dir, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--arms", default="A,B,C,D")
    ap.add_argument("--situations", default="")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--five-hour-stop", type=float, default=0.80)
    ap.add_argument("--seven-day-stop", type=float, default=0.85)
    ap.add_argument("--seed", type=int, default=20261202)
    ap.add_argument("--kind", choices=["exploratory", "validation"], default="exploratory")
    ap.add_argument("--work-root", default=os.environ.get("DEEPTHINKAI_WORK_ROOT", "/tmp/deepthinkai-runs"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sits = sorted(s for s in os.listdir(SITUATIONS) if not args.situations or s.split("-")[0] in args.situations.split(","))
    cells = [{"situation": s, "arm": a, "rep": str(r), "run_id": "%s__%s__r%d" % (s.split("-")[0], a, r)}
             for s in sits for a in args.arms.split(",") for r in range(args.reps)]
    random.Random(args.seed).shuffle(cells)
    results_dir = os.path.join(REPO, "evals", "results", args.kind, args.campaign)
    os.makedirs(results_dir, exist_ok=True)
    print("order:", [c["run_id"] for c in cells])
    if args.dry_run:
        return 0
    env_info = precheck()
    work_root = os.path.join(args.work_root, args.campaign)
    plugins = stage_plugins(os.path.join(work_root, "_plugins"))
    log_path = os.path.join(results_dir, "campaign.json")
    log = json.load(open(log_path)) if os.path.exists(log_path) else {"campaign": args.campaign, "runs": [], "anomalies": []}
    log.update(environment=env_info, params={k: v for k, v in vars(args).items() if k != "dry_run"}, tools=TOOLS)
    for cell in cells:
        out_dir = os.path.join(results_dir, cell["run_id"])
        if os.path.exists(os.path.join(out_dir, "meta.json")):
            print("skip (done):", cell["run_id"])
            continue
        print(now(), "run", cell["run_id"], flush=True)
        meta = run_one(cell, plugins[cell["arm"]], args, out_dir, work_root)
        rate = (meta["stream"]["rate_limits"] or [None])[-1]
        summary = {"run_id": cell["run_id"], "exit": meta["exit_code"], "turns": (meta["stream"].get("result") or {}).get("num_turns"),
                   "model": (meta["stream"].get("init") or {}).get("model"), "leaks": len(meta["leak_hits"]), "rate": rate}
        log["runs"].append(summary)
        print("   ", json.dumps({k: v for k, v in summary.items() if k != "rate"}), "| 5h:",
              ((rate or {}).get("unifiedWindows") or {}).get("five_hour"), flush=True)
        with open(log_path, "w") as fh:
            json.dump(log, fh, indent=2, ensure_ascii=False)
        reason = quota_stop(rate, args.five_hour_stop, args.seven_day_stop)
        if reason:
            log["stopped"] = {"at": now(), "reason": reason}
            with open(log_path, "w") as fh:
                json.dump(log, fh, indent=2, ensure_ascii=False)
            print("STOP:", reason)
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
