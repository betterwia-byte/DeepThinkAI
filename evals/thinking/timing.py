"""Where the time goes, from the traces only (no model call).

  python3 evals/thinking/timing.py DIR [DIR...]     every *.meta.json under DIR, in order

Per child session: wall time (process), duration inside Claude Code, model (API) time, start-up overhead
(wall - inside), turns, tools run, output tokens, context read. Totals show the critical path when calls are
sequential (the sum of wall times).
"""
import glob
import json
import os
import sys


def session(meta_path):
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    res, tools, models = {}, 0, set()
    trace = meta_path.replace(".meta.json", ".jsonl")
    if os.path.exists(trace):
        for line in open(trace, encoding="utf-8"):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "result":
                res = ev
            elif ev.get("type") == "system" and ev.get("subtype") == "init":
                models.add(ev.get("model"))
            msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
            tools += sum(1 for c in msg.get("content") or [] if isinstance(c, dict) and c.get("type") == "tool_use")
    usage = res.get("usage") or {}
    inside = (res.get("duration_ms") or 0) / 1000
    return {"call": os.path.basename(meta_path).replace(".meta.json", ""), "wall": meta.get("seconds") or 0,
            "started": meta.get("started"),
            "inside": round(inside, 1), "api": round((res.get("duration_api_ms") or 0) / 1000, 1),
            "startup": round((meta.get("seconds") or 0) - inside, 1), "turns": res.get("num_turns") or 0, "tools": tools,
            "out_tok": usage.get("output_tokens") or 0,
            "ctx_tok": (usage.get("cache_read_input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0)
            + (usage.get("input_tokens") or 0), "model": ",".join(sorted(m for m in models if m))}


def report(dirs):
    rows = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "**", "*.meta.json"), recursive=True)):
            rows.append({**session(p), "dir": os.path.relpath(os.path.dirname(p), d)})
    total = {k: round(sum(r[k] for r in rows), 1) for k in ("wall", "inside", "api", "startup", "turns", "tools", "out_tok", "ctx_tok")}
    return rows, total


def main(argv):
    rows, total = report(argv)
    print("%-34s %6s %6s %6s %6s %5s %5s %7s %8s %s" % ("appel", "mur s", "dans s", "api s", "démar.", "tours", "outil", "sortie", "contexte", "modèle"))
    for r in rows:
        print("%-34s %6.1f %6.1f %6.1f %6.1f %5d %5d %7d %8d %s" % (
            (r["dir"].split("/")[0][:10] + "/" + r["call"])[:34], r["wall"], r["inside"], r["api"], r["startup"], r["turns"],
            r["tools"], r["out_tok"], r["ctx_tok"], r["model"]))
    print("%-34s %6.1f %6.1f %6.1f %6.1f %5d %5d %7d %8d" % ("TOTAL (%d appels)" % len(rows), total["wall"], total["inside"],
                                                            total["api"], total["startup"], total["turns"], total["tools"],
                                                            total["out_tok"], total["ctx_tok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
