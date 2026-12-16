"""Independent adversarial audit: each (role, model) in its own session, on a throw-away copy of the repository,
without any other auditor's output (to limit confirmation bias).

  python3 evals/adversarial/run.py MODEL[,MODEL...] [ROLE,ROLE...] [--workers=N]

Models are those reachable with the person's Claude subscription. Raw outputs: evals/results/audit-raw/<model>/<role>/
(not versioned). Findings are claims to verify by experiment, not proof.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "skills", "deepthinkai", "scripts"))
import workspace  # noqa: E402
import llm  # noqa: E402

OUT = os.path.join(REPO, "evals", "results", "audit-raw")
TOOLS = "Read,Glob,Grep,Bash"
RESERVED = ("evals/thinking/final2", "evals/thinking/truth/final2")


def run_one(model, role, spec):
    out_dir = os.path.join(OUT, model, role)
    if os.path.isfile(os.path.join(out_dir, "findings.json")):
        return role, model, "déjà fait"
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    copy = workspace._project_copy(REPO)  # what git sees: no raw results, no private files outside the repository
    for hidden in RESERVED:  # the reserved final set must not inspire findings, hence fixes
        shutil.rmtree(os.path.join(copy, hidden), ignore_errors=True)
    try:
        res = llm.ask_json("auditor", spec["roles"][role], system=spec["common"] + "\n\n" + spec["roles"][role],
                           tools=TOOLS, max_turns=40, calls_dir=os.path.join(out_dir, "calls"), cwd=copy, model=model,
                           timeout=1500)
        data = res["data"] if isinstance(res["data"], dict) else {}
    except llm.RoleError as exc:
        data = {"error": str(exc)}
    finally:
        shutil.rmtree(os.path.dirname(copy), ignore_errors=True)
    # a refused or failed session is not a result: kept apart so that a rerun does it again
    name = "error.json" if data.get("error") else "findings.json"
    with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
        json.dump({"model": model, "role": role, **data}, f, ensure_ascii=False, indent=1)
    return role, model, data.get("error") or "%d constats" % len(data.get("findings") or [])


def main(argv):
    spec = json.load(open(os.path.join(HERE, "roles.json"), encoding="utf-8"))
    models = argv[0].split(",")
    pos = [a for a in argv[1:] if not a.startswith("--")]
    roles = pos[0].split(",") if pos else list(spec["roles"])
    workers = int(next((a.split("=")[1] for a in argv if a.startswith("--workers=")), "4"))
    jobs = [(m, r) for m in models for r in roles]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for role, model, status in pool.map(lambda j: run_one(j[0], j[1], spec), jobs):
            print("%-14s %-20s %s" % (role, model, status), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
