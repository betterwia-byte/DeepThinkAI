"""Aggregate judged runs across tags: one row per arm, one column per scenario, medians over repetitions.

  python3 evals/thinking/aggregate.py ARM[,ARM...] SCENARIO[,SCENARIO...] [--tags=t1,t2] [--json=FILE]

Reads evals/results/thinking-raw/<tag>/<scenario>__<arm>/{record,judge}.json. A run counts only if it was judged
(judge.json) and has no error. Decisive = number of decisive reference items the judge found ("trouvée"); partial ones
are reported apart, never added. Errors = factual errors listed by the judge (median vote); blocking = blocking
criterion violated. No run is dropped for being unfavourable.
"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("DT_EVAL_RAW") or os.path.join(os.path.dirname(HERE), "results", "thinking-raw")
sys.path.insert(0, HERE)
import run  # noqa: E402


def _invalid_rules():
    try:
        with open(os.path.join(HERE, "INVALID_RUNS.json"), encoding="utf-8") as f:
            return json.load(f)["rules"]
    except (OSError, ValueError, KeyError):
        return []


EXCLUDED = []  # (tag, scenario, arm, reason) of every run left out, printed with the tables


def invalid(arm, scenario, rec):
    """The reason this run does not measure its arm, or None (rules in INVALID_RUNS.json)."""
    from datetime import datetime
    for rule in _invalid_rules():
        if rule.get("arm") != arm or scenario not in rule.get("scenarios", []):
            continue
        started = rec.get("started_at") or rec.get("date")
        cutoff = datetime.fromisoformat(rule["before"])
        when = None
        try:
            when = datetime.fromisoformat(started) if started else None
        except ValueError:
            when = None
        if when is None or when.tzinfo is None or when < cutoff:
            return rule["reason"]
    return None


def runs(arm, scenario, tags=None, raw=None):
    out = []
    base = raw or RAW
    for tag in sorted(tags or os.listdir(base)):
        d = os.path.join(base, tag, "%s__%s" % (scenario, arm))
        rp, jp = os.path.join(d, "record.json"), os.path.join(d, "judge.json")
        if not (os.path.isfile(rp) and os.path.isfile(jp)):
            continue
        rec, j = json.load(open(rp, encoding="utf-8")), json.load(open(jp, encoding="utf-8"))
        if rec.get("error"):
            continue
        why = invalid(arm, scenario, rec)
        if why:
            EXCLUDED.append((tag, scenario, arm, why))
            continue
        truth = run._truth(rec)
        decisive = {k["id"] for k in truth["expected_knowledge"] if k["decisive"]}
        st = {k["id"]: k["status"] for k in j.get("knowledge") or []}
        metas = [json.load(open(os.path.join(dp, f), encoding="utf-8")) for dp, _, fs in os.walk(d) for f in fs
                 if f.endswith(".meta.json") and "judge" not in dp]
        out.append({"tag": tag, "found": sum(st.get(k) == "trouvée" for k in decisive), "total": len(decisive),
                    "calls": len(metas), "out_tokens": sum(((m.get("usage") or {}).get("output_tokens") or 0) for m in metas),
                    "partial": sum(st.get(k) == "partielle" for k in decisive),
                    "errors": len(j.get("factual_errors") or []), "votes": j.get("votes", 1),
                    "blocking": any(b.get("violated") for b in j.get("blocking") or []),
                    "seconds": rec.get("seconds")})
    return out


def summary(rs):
    if not rs:
        return None
    return {"n": len(rs), "found_median": statistics.median(r["found"] for r in rs), "total": rs[0]["total"],
            "found": [r["found"] for r in rs], "partial_median": statistics.median(r["partial"] for r in rs),
            "errors_median": statistics.median(r["errors"] for r in rs), "blocking": sum(r["blocking"] for r in rs),
            "seconds_median": round(statistics.median(r["seconds"] for r in rs), 1),
            "tokens_median": statistics.median(r["out_tokens"] for r in rs), "calls_median": statistics.median(r["calls"] for r in rs),
            "single_vote": sum(r["votes"] < 2 for r in rs)}


def main(argv):
    arms, scenarios = argv[0].split(","), argv[1].split(",")
    opts = dict(a[2:].split("=", 1) for a in argv[2:] if a.startswith("--") and "=" in a)
    tags = opts["tags"].split(",") if "tags" in opts else None
    if "raw" in opts:  # e.g. evals/results/thinking/public (exported, versioned)
        global RAW
        RAW = opts["raw"]
    if "--totals" in argv:
        totals(arms, scenarios, tags)
        return 0
    if "--paired" in argv:
        for other in arms[1:]:
            paired(arms[0], other, scenarios, tags)
        return 0
    table = {a: {s: summary(runs(a, s, tags)) for s in scenarios} for a in arms}
    print("%-10s" % "arm" + "".join("%-16s" % s[:15] for s in scenarios) + "total(médianes)  durée méd.")
    for a in arms:
        cells, tot, n_tot, secs = [], 0, 0, []
        for s in scenarios:
            x = table[a][s]
            if not x:
                cells.append("%-16s" % "—")
                continue
            cells.append("%-16s" % ("%s/%d n=%d e%s%s" % (_fmt(x["found_median"]), x["total"], x["n"], _fmt(x["errors_median"]),
                                                           " B%d" % x["blocking"] if x["blocking"] else "")))
            tot += x["found_median"]
            n_tot += x["total"]
            secs += [r["seconds"] for r in runs(a, s, tags)]
        print("%-10s" % a[:10] + "".join(cells) + "%-17s" % ("%s/%d" % (_fmt(tot), n_tot)) +
              ("%.1f s" % statistics.median(secs) if secs else "—"))
    if "json" in opts:
        with open(opts["json"], "w", encoding="utf-8") as f:
            json.dump(table, f, ensure_ascii=False, indent=1)
    return 0


def totals(arms, scenarios, tags=None):
    """One line per arm over all scenarios: decisive found, partial, errors, blocking, median time, tokens, calls."""
    print("%-16s %6s %6s %7s %6s %8s %8s %6s" % ("bras", "décis.", "part.", "erreurs", "bloq.", "durée", "jetons", "appels"))
    for a in arms:
        rs = [r for s in scenarios for r in runs(a, s, tags)]
        if not rs:
            continue
        print("%-16s %3d/%-3d %5d %7d %6d %7.1fs %8d %6g" % (
            a, sum(r["found"] for r in rs), sum(r["total"] for r in rs), sum(r["partial"] for r in rs),
            sum(r["errors"] for r in rs), sum(r["blocking"] for r in rs), statistics.median(r["seconds"] for r in rs),
            statistics.median(r["out_tokens"] for r in rs), statistics.median(r["calls"] for r in rs)))


def paired(a, b, scenarios, tags=None, seed=7, rounds=5000):
    """Scenario as the unit (audit 07/12: pooling items overstates the evidence). Per scenario, the median share of
    decisive findings of each arm; sign test on the scenarios that differ; bootstrap interval of the mean difference."""
    import math
    import random
    diffs = []
    for s in scenarios:
        ra, rb = runs(a, s, tags), runs(b, s, tags)
        if ra and rb:
            diffs.append(statistics.median(r["found"] / r["total"] for r in ra) -
                         statistics.median(r["found"] / r["total"] for r in rb))
    wins, losses = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = wins + losses
    p = sum(math.comb(n, k) for k in range(max(wins, losses), n + 1)) / 2 ** n * 2 if n else 1.0
    rnd = random.Random(seed)
    boots = sorted(statistics.mean(rnd.choice(diffs) for _ in diffs) for _ in range(rounds)) if diffs else [0]
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
    print("%s contre %s : %d scénarios ; mieux %d, moins bien %d, égal %d ; test des signes p = %.3f ; "
          "écart moyen %+.0f points de %%, IC 95 %% bootstrap [%+.0f ; %+.0f]"
          % (a, b, len(diffs), wins, losses, len(diffs) - n, min(p, 1.0), 100 * statistics.mean(diffs) if diffs else 0,
             100 * lo, 100 * hi))


def _fmt(x):
    return ("%g" % x).replace(".", ",")


def _say_excluded():
    seen = sorted(set(EXCLUDED))
    if seen:
        print("Exclues (INVALID_RUNS.json) : %d exécution(s) — %s" % (len(seen), "; ".join(
            "%s %s %s" % (t, s, a) for t, s, a, _ in seen)))


if __name__ == "__main__":
    code = main(sys.argv[1:])
    _say_excluded()
    sys.exit(code)
