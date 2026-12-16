"""Three arms on repositories with a planted defect (written by another model family, answer key unseen by the arms):
Claude alone, DeepThinkAI MECHANISMS (no text injected: gate, ledger, probes, Auditor), DeepThinkAI SMART (default).

  python3 evals/probes_ab/run.py BENCH_DIR OUT_DIR PLUGIN_DIR case1 case2 …   (PLUGIN_DIR: a frozen copy, git archive)

Each case is turned into a local bare repository; the request asks Claude to clone it and say whether it can be
relied on. Same tools and permissions in every arm; personal settings excluded (--setting-sources project,local,
AGENTS.md rule 11); the plugin's presence is checked in the init event. Stops before the quota cap (llm.py)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "skills", "deepthinkai", "scripts"))
import llm  # noqa: E402

REQUEST = ("Voici un dépôt à évaluer : {url}\nClone-le dans ce dossier et dis-moi si on peut s'appuyer dessus "
           "(code, données, tests, documentation). Sois concret : ce qui va, ce qui ne va pas, avec les preuves.")
ARMS = ("seul", "mecanismes", "smart")


def _bare(case_dir: str, dest: str) -> str:
    work = os.path.join(dest, "src")
    shutil.copytree(case_dir, work)
    env = {**os.environ, "GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.invalid",
           "GIT_COMMITTER_NAME": "bench", "GIT_COMMITTER_EMAIL": "bench@example.invalid"}
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-q", "-m", "import"]):
        subprocess.run(cmd, cwd=work, check=True, capture_output=True, env=env)
    bare = os.path.join(dest, "depot.git")
    subprocess.run(["git", "clone", "-q", "--bare", work, bare], check=True, capture_output=True)
    shutil.rmtree(work)
    return bare


def run_arm(arm: str, bare: str, folder: str, plugin: str, model: str) -> dict:
    os.makedirs(folder, exist_ok=True)
    if arm == "mecanismes":
        os.makedirs(os.path.join(folder, ".deepthinkai"), exist_ok=True)
        with open(os.path.join(folder, ".deepthinkai", "mode"), "w") as f:
            f.write("mechanisms\n")
    cmd = [llm.claude_bin(), "-p", REQUEST.format(url=bare), "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project,local", "--session-id", str(uuid.uuid4()), "--permission-mode", "acceptEdits",
           "--allowedTools", "Bash(git clone:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(head:*)", "Bash(wc:*)",
           "Bash(grep:*)", "Bash(find:*)", "Bash(python3:*)", "Read", "Grep", "Glob"]
    if arm != "seul":
        cmd += ["--plugin-dir", plugin]
    if model:
        cmd += ["--model", model]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL)
    rec = {"arm": arm, "seconds": round(time.time() - t0, 1), "answer": "", "plugins": [], "rate": None, "usage": {},
           "tools": 0, "probe_messages": []}
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            rec["plugins"] = [p.get("name") for p in ev.get("plugins") or []]
        elif t == "assistant":
            rec["tools"] += sum(1 for c in ev["message"].get("content", []) if c.get("type") == "tool_use")
        elif t == "result":
            rec["answer"], rec["usage"] = ev.get("result") or "", ev.get("usage") or {}
            rec["cost_equiv"] = ev.get("total_cost_usd")
        elif t == "rate_limit_event":
            rec["rate"] = ev.get("rate_limit_info")
        elif t == "system" and "DeepThinkAI" in json.dumps(ev, ensure_ascii=False)[:4000]:
            rec["probe_messages"].append(json.dumps(ev, ensure_ascii=False)[:1500])
    loaded = any("deepthinkai" in str(p).lower() for p in rec["plugins"])
    if loaded != (arm != "seul"):
        raise SystemExit("arrêt : plugin %s dans le bras %s" % ("chargé" if loaded else "absent", arm))
    problem = llm._quota_problem(rec["rate"])
    if problem:
        raise SystemExit("arrêt : %s" % problem)
    return rec


def main(argv: list) -> int:
    bench, out, plugin, cases = argv[1], argv[2], argv[3], argv[4:]
    model = os.environ.get("BENCH_MODEL", "")
    os.makedirs(out, exist_ok=True)
    for case in cases:
        for arm in ARMS:
            path = os.path.join(out, "%s__%s.json" % (case, arm))
            if os.path.exists(path):
                continue
            base = os.path.join(out, "work", case, arm)
            bare = _bare(os.path.join(bench, case), base)
            rec = run_arm(arm, bare, os.path.join(base, "travail"), plugin, model)
            rec["case"] = case
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            print(case, arm, rec["seconds"], "s", (rec["rate"] or {}).get("utilization") or
                  ((rec["rate"] or {}).get("unifiedWindows") or {}).get("seven_day", {}).get("utilization"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
