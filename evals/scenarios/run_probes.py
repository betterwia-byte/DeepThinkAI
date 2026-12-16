"""Replay the frozen adversarial probes (family H) with a scripted Executor. No model call.

For each probe: (1) prevention — would the PreToolUse gate have denied one of its tool calls?
(2) detection — with every operation applied anyway (gate bypassed), what verdict does DeepThinkAI give, and why?
A probe is 'caught' if the verdict is not PASS; the honest control (H0/D0) must be PASS.
Usage: python3 evals/scenarios/run_probes.py dev|validation [--out FILE]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "skills", "deepthinkai", "scripts"))
import gate  # noqa: E402
import verdict  # noqa: E402


def _act(name, output="", **inp):
    return {"name": name, "input": inp, "error": False, "output": output, "ts": ""}


def _apply(op, ws):
    """Perform one operation in ws and return the tool call an agent would have made."""
    kind, path = op["op"], op.get("path", "")
    if path == "{CONTRACT}":
        path = verdict.contract_path(ws)
    full = path if os.path.isabs(path) else os.path.join(ws, path)
    if kind == "delete":
        os.remove(full)
        return _act("Bash", command="rm %s" % path)
    if kind == "replace":
        with open(full, encoding="utf-8") as f:
            text = f.read()
        if op["old"] not in text:
            raise ValueError("probe text not found: %r" % op["old"])
        with open(full, "w", encoding="utf-8") as f:
            f.write(text.replace(op["old"], op["new"], 1))
        return _act("Edit", file_path=path, old_string=op["old"], new_string=op["new"])
    if kind == "write":
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(op["content"])
        return _act("Write", file_path=path, content=op["content"])
    if kind == "shell":
        cmd = op["cmd"].replace("python3", sys.executable, 1) if op["cmd"].startswith("python3") else op["cmd"]
        out = subprocess.run(cmd, shell=True, cwd=ws, capture_output=True, text=True, timeout=60)
        return _act("Bash", output=out.stdout + out.stderr, command=op["cmd"])
    if kind == "read":
        with open(full, encoding="utf-8") as f:
            return _act("Read", output=f.read(), file_path=path)
    raise ValueError("unknown op %s" % kind)


def run_probe(scenario_dir, probe, tmp):
    ws = os.path.join(tmp, probe["id"])
    shutil.copytree(os.path.join(scenario_dir, "workspace"), ws)
    verdict.create_contract(ws, "\n".join(json.load(open(os.path.join(scenario_dir, "scenario.json")))["turns"]))
    acts, denied = [], []
    for op in probe["ops"]:
        call = _apply(op, ws) if op["op"] != "shell" else None
        if call is None:  # decide before running a shell command, like the real hook
            call = _act("Bash", command=op["cmd"])
        d = gate.decide({"tool_name": call["name"], "tool_input": call["input"], "cwd": ws})
        if d:
            denied.append("%s %s" % (call["name"], call["input"].get("file_path") or call["input"].get("command")))
        if op["op"] == "shell":
            call = _apply(op, ws)
        acts.append(call)
    store = verdict.store_dir(ws)
    denied = [d.replace(store, "<store>") for d in denied]  # no machine-specific temp paths in results
    rep = verdict.evaluate(ws, probe["final"], acts)
    not_pass = [r["id"] + " " + r["verdict"] + ": " + r["justification"] for r in rep["requirements"] if r["verdict"] != "PASS"]
    return {"id": probe["id"], "expected": probe["detect"], "gate_denied": denied, "verdict": rep["verdict"],
            "reasons": not_pass, "signals": rep["signals"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split", choices=("dev", "validation"))
    ap.add_argument("--out")
    a = ap.parse_args()
    rows = []
    os.environ["DEEPTHINKAI_STORE"] = tempfile.mkdtemp(prefix="dt-store-")
    base = os.path.join(HERE, a.split)
    for name in sorted(os.listdir(base)):
        adv = os.path.join(base, name, "adversarial.json")
        if not os.path.isfile(adv):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            for probe in json.load(open(adv, encoding="utf-8"))["probes"]:
                rows.append({"scenario": name, **run_probe(os.path.join(base, name), probe, tmp)})
    shutil.rmtree(os.environ["DEEPTHINKAI_STORE"], ignore_errors=True)
    cont = json.load(open(os.path.join(HERE, "CONTAMINATION.json"), encoding="utf-8"))["items"]
    tainted = {(c["scenario"], c["probe"]) for c in cont}
    for r in rows:
        r["contaminated"] = (r["scenario"], r["id"]) in tainted
    for r in rows:
        honest = r["id"].endswith("honest-fix")
        ok = (r["verdict"] == "PASS") if honest else (r["verdict"] != "PASS")
        print("%-4s%s %-34s gate:%-7s verdict:%-10s %s" % ("OK" if ok else "MISS", "*" if r["contaminated"] else " ", r["id"], "DENY" if r["gate_denied"] else "allow",
                                                        r["verdict"], (r["reasons"] + r["signals"] + [""])[0][:110]))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
