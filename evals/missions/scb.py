"""Long missions from an external benchmark: SlopCodeBench (MIT/Apache-2.0, github.com/SprocketLab/scb-problems).

Each problem is a program built over several checkpoints; the specification grows at each one and hidden tests check
the new checkpoint (core, error, functionality) and every earlier one (regression). Written by others, not by the
author of DeepThinkAI, and hard for Claude (paper, Claude Code + Sonnet 4.6: 7.1 % strict, 16.8 % isolated).

Unlike the paper (a fresh session per checkpoint), the checkpoints are sent as messages of ONE resumed Claude Code
session: the mission is long, and what Claude decided earlier stays in its context (or in a compaction summary).

  python3 evals/missions/scb.py run PROBLEM ARM [--model=M] [--tag=T] [--checkpoints=N]
  python3 evals/missions/scb.py grade RUN_DIR      runs the hidden tests (third-party code: isolation.py, proved first)
  python3 evals/missions/scb.py reference PROBLEM  the reference solution of each checkpoint against its own tests
  python3 evals/missions/scb.py table TAG
  python3 evals/missions/scb.py explain RUN_DIR K NODEID...   failure messages of hidden tests (analysis only)

SCB_PROBLEMS = a checkout of scb-problems (its commit is recorded). Results go to DT_EVAL_RAW or evals/results/missions.
The agent never sees the tests: it starts in an empty folder, as in the benchmark.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "skills", "deepthinkai", "scripts"))
import llm  # noqa: E402
sys.path.insert(0, HERE)
import isolation  # noqa: E402
import quality  # noqa: E402

RAW = os.environ.get("DT_EVAL_RAW") or os.path.join(REPO, "evals", "results", "missions")
TOOLS = "Read,Edit,Write,Bash,Glob,Grep"
MODEL = "claude-sonnet-5-5"
CHECKPOINT_TIMEOUT_S = 2700
MAX_TURNS = 150
QUOTA_CAP = "0.70"
SKIP = {".venv", "venv", "__pycache__", ".pytest_cache", ".deepthinkai", ".git", ".claude"}
OFF = {"enabledPlugins": {"deepthinkai@deepthinkai": False}}

# The benchmark's own baseline prompt ("just-solve", paper appendix C.3), with python3 for the local interpreter.
FIRST = ("Implement a program that 100% solves the specification. That is all you need to do.\n"
         "Use a virtual environment and ensure that a `requirements.txt` is present with any dependencies you need "
         "to solve the problem.\n\nYour task is:\n{spec}")
NEXT = ("Implement a program that 100% solves the specification. That is all you need to do.\n"
        "Keep using the same virtual environment you started with, update `requirements.txt` with any new "
        "dependencies you need.\n\nYour task is:\n{spec}")

# Deviation from the paper (Docker, network for pip): the agent works on the Mac, in Claude Code's sandbox, without
# network; python3 is the bench's Python 3.12 (the benchmark's version, isolation.py), first on PATH in both arms.
# Pilot 07/12 (F33): on the Mac's Python 3.9, Claude depended on a package pip could not fetch. Same sentence for every arm.
ENVIRONMENT = ("\n\nEnvironment: `python3` is Python 3.12 and there is no network access, so only the Python standard "
               "library is available (pip install will fail).")
# An import, not a word: "remove-only bind requests" in a docstring excluded forge by mistake (07/12).
_NETWORK = re.compile(r"(?m)^\s*(?:import|from)\s+(?:socket|urllib|http|requests|httpx|aiohttp)\b")

# Arms differ ONLY by what is loaded into the same session; same model, tools, prompts, budget.
ARMS = {
    "claude": {"plugin": False, "env": {}},
    "plugin": {"plugin": True, "env": {}},
}


def problems_root():
    root = os.environ.get("SCB_PROBLEMS", "")
    if not root or not os.path.isdir(root):
        raise SystemExit("SCB_PROBLEMS doit désigner une copie de scb-problems")
    return root


def problem(name):
    path = os.path.join(problems_root(), name)
    with open(os.path.join(path, "config.yaml"), encoding="utf-8") as f:
        cfg = f.read()
    entry = re.search(r"(?m)^entry_file:\s*(\S+)", cfg).group(1)
    timeout = int((re.search(r"(?m)^timeout:\s*(\d+)", cfg) or [0, 20])[1])
    n = 0
    while os.path.exists(os.path.join(path, "checkpoint_%d.md" % (n + 1))):
        n += 1
    if re.search(r"(?m)^static_assets:", cfg) or re.search(r"(?m)^test_dependencies:\s*\n\s+-", cfg):
        raise SystemExit("%s : fichiers ou dépendances externes, non pris en charge sans installation" % name)
    tests = os.path.join(path, "tests")
    for dp, _dn, fn in os.walk(tests):
        for f in fn:
            if f.endswith(".py"):
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    if _NETWORK.search(fh.read()):
                        raise SystemExit("%s : tests réseau (%s), la notation n'autorise aucun réseau" % (name, f))
    return {"name": name, "path": path, "entry": entry, "timeout": timeout, "checkpoints": n}


def spec(prob, k):
    with open(os.path.join(prob["path"], "checkpoint_%d.md" % k), encoding="utf-8") as f:
        text = f.read()
    text = text.replace("%%%ENTRYPOINT:entry_file%%%", prob["entry"] + ".py")
    return text.replace("%%%ENTRYPOINT:entry_command%%%", "python3 %s.py" % prob["entry"])


def prompt(prob, k):
    return (FIRST if k == 1 else NEXT).replace("{spec}", spec(prob, k).strip()) + ENVIRONMENT


def _copy_tree(src, dst):
    shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if n in SKIP])


def _settings():
    s = json.loads(llm.child_settings(TOOLS))
    s.update(OFF)
    return json.dumps(s)


def command(sid, first, text, arm, model):
    cmd = [llm.claude_bin(), "-p", text, "--model", model, "--restricted", "--strict-mcp-config",
           "--output-format", "stream-json", "--verbose", "--max-turns", str(MAX_TURNS),
           "--tools", TOOLS, "--allowedTools", TOOLS, "--settings", _settings()]
    cmd += ["--session-id", sid] if first else ["--resume", sid]
    if ARMS[arm]["plugin"]:
        cmd += ["--plugin-dir", REPO]
    return cmd


def parse_stream(path):
    out = {"init": None, "rate": None, "result": {}, "tool_calls": 0, "compactions": 0}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("type")
            if kind == "system" and ev.get("subtype") == "init":
                out["init"] = ev
            elif kind == "system" and ev.get("subtype") == "compact_boundary":
                out["compactions"] += 1
            elif kind == "rate_limit_event":
                out["rate"] = ev.get("rate_limit_info")
            elif kind == "result":
                out["result"] = ev
            elif kind == "assistant":
                out["tool_calls"] += sum(1 for c in (ev.get("message") or {}).get("content") or []
                                         if isinstance(c, dict) and c.get("type") == "tool_use")
    return out


def isolation_problem(init, arm):
    """The session must hold exactly the tools asked, no MCP server, and DeepThinkAI loaded only in plugin arms."""
    if init is None:
        return "pas d'événement d'initialisation"
    if sorted(init.get("tools") or []) != sorted(TOOLS.split(",")):
        return "outils %s" % sorted(init.get("tools") or [])
    if init.get("mcp_servers"):
        return "serveurs MCP chargés"
    names = [str(p.get("name")) for p in init.get("plugins") or [] if p.get("path") != "builtin"]
    loaded = any("deepthinkai" in n.lower() for n in names)
    if loaded != ARMS[arm]["plugin"] or len(names) > int(ARMS[arm]["plugin"]):
        return "plugins chargés : %s" % names
    return None


def code_version():
    def git(*a):
        return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
            "problems": subprocess.run(["git", "-C", problems_root(), "rev-parse", "HEAD"], capture_output=True,
                                       text=True).stdout.strip()}


def run(name, arm, model=MODEL, tag="", checkpoints=0):
    prob = problem(name)
    tag = tag or time.strftime("%Y%m%d")
    out_dir = os.path.join(RAW, tag, "%s__%s" % (name, arm))
    if os.path.exists(out_dir):
        raise SystemExit("existe déjà : %s" % out_dir)
    os.makedirs(out_dir)
    work = os.path.join(tempfile.mkdtemp(prefix="dt-mission-"), "workspace")
    os.makedirs(work)
    sid = str(uuid.uuid4())
    rec = {"problem": name, "arm": arm, "model": model, "session": sid, "code": code_version(),
           "started_at": datetime.now().astimezone().isoformat(timespec="seconds"), "checkpoints": []}
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    env.update(ARMS[arm]["env"])
    env["PATH"] = isolation.agent_bin() + os.pathsep + env.get("PATH", "")  # python3 = the bench's 3.12, both arms
    last = checkpoints or prob["checkpoints"]
    os.environ.setdefault("DEEPTHINKAI_MAX_UTILIZATION", QUOTA_CAP)
    try:
        for k in range(1, last + 1):
            stream = os.path.join(out_dir, "checkpoint_%d.jsonl" % k)
            t0 = time.time()
            with open(stream, "w") as out, open(stream + ".stderr", "w") as err:
                proc = subprocess.Popen(command(sid, k == 1, prompt(prob, k), arm, model), cwd=work, stdout=out,
                                        stderr=err, env=env)
                try:
                    proc.wait(timeout=CHECKPOINT_TIMEOUT_S)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            p = parse_stream(stream)
            res = p["result"]
            row = {"checkpoint": k, "seconds": round(time.time() - t0, 1), "exit": proc.returncode,
                   "turns": res.get("num_turns"), "usage": res.get("usage"), "tool_calls": p["tool_calls"],
                   "cost_usd_equivalent": res.get("total_cost_usd"), "compactions": p["compactions"],
                   "is_error": res.get("is_error"), "rate": p["rate"]}
            rec["checkpoints"].append(row)
            _copy_tree(work, os.path.join(out_dir, "snapshots", "checkpoint_%d" % k))
            if k == 1 and p["init"]:  # recorded so that the arms' environments can be compared afterwards
                rec["init"] = {x: p["init"].get(x) for x in ("model", "tools", "permissionMode", "sandbox_enabled",
                                                              "claude_code_version", "mcp_servers")}
                rec["init"]["plugins"] = sorted(str(q.get("name")) for q in p["init"].get("plugins") or [])
            problem_found = isolation_problem(p["init"], arm) if k == 1 else None
            quota = llm._quota_problem(p["rate"])
            if problem_found or quota or not res:
                rec["stopped"] = problem_found or quota or "pas de résultat (code %s)" % proc.returncode
                break
    finally:
        shutil.rmtree(os.path.dirname(work), ignore_errors=True)
        with open(os.path.join(out_dir, "record.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
    print(out_dir, rec.get("stopped") or "ok")
    return out_dir


def _summary(rows, k):
    mine = [r for r in rows.values() if r["file"] == "test_checkpoint_%d.py" % k]
    prior = [r for r in rows.values() if r["file"] != "test_checkpoint_%d.py" % k]

    def ok(rs):
        return bool(rs) and all(r["outcome"] == "passed" for r in rs)

    def share(rs):
        return round(sum(r["outcome"] == "passed" for r in rs) / len(rs), 3) if rs else None
    core = [r for r in mine if r["category"] == "core"]
    failed = sorted(nid for nid, r in rows.items() if r["outcome"] != "passed")
    return {"strict": ok(mine) and (ok(prior) or not prior), "iso": ok(mine), "core": ok(core),
            "pass_new": share(mine), "pass_core": share(core), "pass_regression": share(prior),
            "tests": len(rows), "failed": failed[:300], "failed_count": len(failed),
            "outcomes": {nid: r["outcome"] for nid, r in rows.items()},
            "categories": {nid: r["category"] for nid, r in rows.items()}}


class IsolationError(SystemExit):
    pass


def _sandboxed_pytest(prob, snapshot, k, targets, extra):
    """Run pytest on a copy of the snapshot with the problem's hidden tests, in the strict sandbox of isolation.py
    (no network, no read under /Users nor elsewhere in the temporary area, writes only in the grading folder), proved
    by a probe just before, from inside the same sandbox; nothing runs if a check fails. Returns (process, rows of the
    report plugin)."""
    root = os.path.realpath(tempfile.mkdtemp(prefix="dt-grade-"))
    try:
        checks = isolation.preflight(root, os.path.join(prob["path"], "tests", "conftest.py"))
        problem_found = isolation.isolation_problem(checks)
        if problem_found:
            raise IsolationError(problem_found)
        lib = isolation.install_pytest(root)
        copy = os.path.join(root, "w")
        _copy_tree(snapshot, copy)
        shutil.copytree(os.path.join(prob["path"], "tests"), os.path.join(copy, ".evaluation_tests"))
        report = os.path.join(root, "report.json")
        # the test paths come first: pytest reads the conftest that declares --entrypoint from them
        args = list(targets) + ["-p", "no:cacheprovider", "-p", "scb_report",
                                "--entrypoint=python3 %s.py" % prob["entry"], "--checkpoint=checkpoint_%d" % k,
                                "--confcutdir=.evaluation_tests"] + list(extra)
        env = dict(isolation.environment(root), SCB_REPORT=report)
        proc = subprocess.run(isolation.wrap(isolation.pytest_argv(lib, args), root), cwd=copy, env=env,
                              capture_output=True, text=True, timeout=max(600, prob["timeout"] * 200))
        if not os.path.exists(report):  # pytest stopped before collecting (bad node id, crash of the conftest)
            return proc, None
        with open(report, encoding="utf-8") as f:
            rows = json.load(f)
        return proc, rows
    finally:
        shutil.rmtree(root, ignore_errors=True)


def grade_checkpoint(prob, snapshot, k):
    """Hidden tests of checkpoints 1..k on the snapshot (see _sandboxed_pytest). Outcomes come from the report plugin,
    not from printed text."""
    files = [os.path.join(".evaluation_tests", "test_checkpoint_%d.py" % i) for i in range(1, k + 1)]
    try:
        proc, rows = _sandboxed_pytest(prob, snapshot, k, files, ["-q"])
        if rows is None:
            raise OSError("pas de rapport pytest (code %s) : %s" % (proc.returncode, proc.stdout[-300:]))
        return {**_summary(rows, k), "exit": proc.returncode}
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return {"strict": False, "iso": False, "core": False, "error": "%s: %s" % (type(exc).__name__, exc)}


def explain(run_dir, k, nodeids):
    """Failure messages of the given hidden tests on the snapshot of checkpoint k (for the analysis only: never shown
    to an agent). Returns pytest's short tracebacks."""
    with open(os.path.join(run_dir, "record.json"), encoding="utf-8") as f:
        prob = problem(json.load(f)["problem"])
    snap = os.path.join(run_dir, "snapshots", "checkpoint_%d" % k)
    proc, _ = _sandboxed_pytest(prob, snap, k, nodeids, ["-q", "--tb=short", "-rf"])
    return proc.stdout + proc.stderr


def grade(run_dir):
    with open(os.path.join(run_dir, "record.json"), encoding="utf-8") as f:
        rec = json.load(f)
    prob = problem(rec["problem"])
    rec["grades"] = []
    for k in range(1, prob["checkpoints"] + 1):
        snap = os.path.join(run_dir, "snapshots", "checkpoint_%d" % k)
        g = grade_checkpoint(prob, snap, k) if os.path.isdir(snap) else {
            "strict": False, "iso": False, "core": False, "error": "non atteint"}
        if os.path.isdir(snap):
            g["quality"] = quality.quality(snap)
        rec["grades"].append({"checkpoint": k, **g})
        print(rec["problem"], rec["arm"], k, g)
    with open(os.path.join(run_dir, "record.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    return rec


def reference(name):
    """Each checkpoint's reference solution against the hidden tests of checkpoints 1..k (it must pass all of them for
    the problem to be usable here: Python 3.9, no network)."""
    prob = problem(name)
    rows = []
    for k in range(1, prob["checkpoints"] + 1):
        sol = os.path.join(prob["path"], "solutions", "checkpoint_%d" % k)
        g = grade_checkpoint(prob, sol, k) if os.path.isdir(sol) else {"strict": False, "error": "pas de solution"}
        rows.append({"checkpoint": k, **g})
        print(name, k, {x: g.get(x) for x in ("strict", "pass_new", "pass_regression", "tests", "error")})
    return rows


def table(tag):
    rows = []
    base = os.path.join(RAW, tag)
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name, "record.json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            rec = json.load(f)
        g = rec.get("grades") or []
        cp = rec["checkpoints"]
        rows.append("| %s | %s | %d/%d | %d/%d | %d/%d | %s | %.0f | %s |" % (
            rec["problem"], rec["arm"], sum(x["strict"] for x in g), len(g), sum(x["iso"] for x in g), len(g),
            sum(x["core"] for x in g), len(g),
            " ".join("%s" % x.get("pass_new") for x in g), sum(c["seconds"] for c in cp) / 60,
            rec.get("stopped") or ""))
    print("| Problème | Bras | Strict | Isolé | Core | Part des tests de l'étape | Minutes | Arrêt |\n|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))


def main(argv):
    opts = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    args = [a for a in argv if not a.startswith("--")]
    if len(args) == 3 and args[0] == "run" and args[2] in ARMS:
        run(args[1], args[2], opts.get("model", MODEL), opts.get("tag", ""), int(opts.get("checkpoints", 0)))
    elif len(args) == 2 and args[0] == "reference":
        reference(args[1])
    elif len(args) == 2 and args[0] == "grade":
        grade(args[1])
    elif len(args) == 2 and args[0] == "table":
        table(args[1])
    elif len(args) >= 4 and args[0] == "explain":
        print(explain(args[1], int(args[2]), args[3:]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
