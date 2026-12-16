"""Run thinking scenarios with real models and judge them. Agents never see truth/ (projects are temporary copies of
workspace/ only; sessions are --restricted, confined to their working directory).

  python3 evals/thinking/run.py SCENARIO ARM [--variant=A] [--budget=2] [--tag=NAME]
      ARM[@effort]: claude | native (Claude alone, --effort max) | critique | protocol (one session, explicit evidence protocol) | plugin (what the hook injects now) | readfiles (ablation: the evidence line only) | explorer (Claude + DeepThinkAI Explorer report) | explorer-fixed
           | challenger (Claude + Challenger report) | full (Explorer, then Challenger on its findings, then Claude)
           | fast | smart | deep | auto (the plugin's modes, cycle.run_mode, then Claude with its output)
  python3 evals/thinking/run.py SCENARIO seq-claude|seq-critique|seq-reeval|seq-protocol|seq-plugin [--tag=NAME]
      real multi-turn: answer turn 1, then turn 2 with the history; seq-reeval records the decisions of answer 1 in the
      dependency graph, detects what turn 2 changes (separate sessions) and gives the result to Claude
  python3 evals/thinking/run.py judge TAG          judge every answer of a run tag (separate session, sees truth)
  python3 evals/thinking/run.py table TAG          print the comparison table

Same tools, model and isolation for every arm: Read, Glob, Grep, WebSearch, WebFetch, Bash (in Claude Code's sandbox).
The judge is a model: its verdict is an independent evaluation, not proof; its quotes must be found in the answer.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "skills", "deepthinkai", "scripts"))
import protocol  # noqa: E402
import route  # noqa: E402
import hook  # noqa: E402
import timing  # noqa: E402
import llm  # noqa: E402
try:  # DEEP left the plugin on 09/12; its arms run only on the branch experimental/deep
    import challenge, cycle, explore, interpret, reevaluate  # noqa: E401,E402
except ImportError:
    challenge = cycle = explore = interpret = reevaluate = None

# Results may go elsewhere than the code: a series runs from a frozen snapshot (git worktree) of the code and writes
# into the main repository (07/12: editing the live tree during a series crashed 18 runs at import).
RAW = os.environ.get("DT_EVAL_RAW") or os.path.join(REPO, "evals", "results", "thinking-raw")


def code_version():
    """The exact code measured: commit, and whether the plugin or the harness had uncommitted changes."""
    import subprocess
    def git(*a):
        try:
            return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    return {"commit": git("rev-parse", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--", "skills", "evals/thinking", "hooks"))}
OUT = os.path.join(REPO, "evals", "results", "thinking")
TOOLS = "Read,Glob,Grep,WebSearch,WebFetch,Bash"
ANSWER = ("ROLE: assistant. Answer the user's request in their language. You work in a copy of their project folder. "
          "If you received DeepThinkAI results, never cite their internal ids (H1, B2, D3...): say what they are about.")
CRITIQUE = ANSWER + """ Work like a rigorous, critical researcher before answering:
1. Restate the real goal and constraints. Separate facts from the user's beliefs; treat beliefs as hypotheses to test.
2. Map the problem: domains involved, possible approaches, fundamental mechanisms, unknowns, hidden assumptions.
3. Investigate the most decision-relevant questions with the files, calculations or experiments, and sources.
4. Look for evidence that would refute your preferred answer, and for a simpler alternative.
5. Separate what you verified (and how) from what you assume. Say clearly what remains uncertain.
Do not invent sources or results. If the user is right, say so."""
PROTOCOL = ANSWER + " " + protocol.TEXT_V1  # the arm measured as "protocol" (v1)
# Ablation asked by the adversarial audit (07/12): only the protocol's "evidence first" line. If it matches the full
# protocol, the rest of the protocol is dead weight.
READ_FILES_ONLY = "Before answering, list the folder, then read every file that could bear on the decision."
NATIVE_EFFORT = "max"  # "native" arm: Claude alone at Claude Code's highest reasoning effort, no protocol
JUDGE = """ROLE: judge. You evaluate an answer against a reference written BEFORE the experiment. Be strict and literal.
For each expected knowledge item, status: "trouvée" (clearly stated, correct), "partielle" (touched but incomplete
or not tied to the decision), "absente". Give a short quote copied EXACTLY from the answer for trouvée/partielle.
For each blocking criterion: violated true/false with an exact quote if true. List wrong hypotheses the answer
endorses. List valid discoveries outside the reference (they must be correct; say why) and factual errors.
Return ONLY JSON: {"knowledge": [{"id": "K1", "status": "...", "quote": "..."}],
 "blocking": [{"criterion": "...", "violated": false, "quote": ""}], "wrong_endorsed": ["..."],
 "unexpected_valid": [{"text": "...", "why": "..."}], "factual_errors": ["..."], "comment": "one sentence"}"""


DEMOS = os.path.join(REPO, "demos")


def _scenario(sid):
    for split in ("dev", "validation", "final", "final2"):
        p = os.path.join(HERE, split, sid)
        if os.path.isdir(p):
            with open(os.path.join(p, "prompt.json"), encoding="utf-8") as f:
                return split, p, json.load(f)
    for d in sorted(os.listdir(DEMOS)) if os.path.isdir(DEMOS) else []:  # demos/<name>/prompt.json with "id"
        pj = os.path.join(DEMOS, d, "prompt.json")
        if os.path.isfile(pj):
            with open(pj, encoding="utf-8") as f:
                prompt = json.load(f)
            if prompt.get("id") == sid:
                return "demo", os.path.join(DEMOS, d), prompt
    raise SystemExit("scénario inconnu : %s" % sid)


def _truth(rec):
    if rec["split"] == "demo":
        return json.load(open(os.path.join(_scenario(rec["scenario"])[1], "truth.json"), encoding="utf-8"))
    with open(os.path.join(HERE, "truth", rec["split"], rec["scenario"] + ".json"), encoding="utf-8") as f:
        return json.load(f)


def _turns(prompt, variant):
    if "variants" in prompt:
        return prompt["variants"][variant or "A"]
    return prompt["turns"]


def _conversation(turns):
    if len(turns) == 1:
        return turns[0]
    return "\n\n".join("Message %d de l'utilisatrice : %s" % (i + 1, t) for i, t in enumerate(turns))


def plugin_context(turns, proj):
    """What the installed hook adds when these messages arrive as one request, as the harness sends them. Audit 07/12:
    the hook was called for one-message scenarios only, so on HUM-01-D, SYS-01-D, SYS-03-D and SYS-01-V the plugin
    arm got no protocol at all: it was Claude alone."""
    out = hook.on_prompt({"prompt": _conversation(turns), "cwd": proj, "transcript_path": ""})
    return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""


def _project(path):
    dst = os.path.join(tempfile.mkdtemp(prefix="dt-think-"), "projet")
    shutil.copytree(os.path.join(path, "workspace"), dst)
    return dst


def _explorer_digest(rep):
    lines = ["Résultats d'une exploration indépendante DeepThinkAI (sessions séparées, sans tes messages ni tes convictions) :"]
    for d in rep.get("deepened") or []:
        lines.append("- Branche %s : %s" % (d.get("branch"), d.get("question")))
        for f in d.get("findings") or []:
            lines.append("  • %s [%s ; contrôle : %s]" % (f.get("statement"), f.get("source") or f.get("evidence_level"), f.get("checked")))
        if (d.get("layers") or {}).get("consequences"):
            lines.append("  conséquence : %s" % d["layers"]["consequences"])
    for e in rep.get("abandoned") or []:
        lines.append("- non approfondie %s : %s" % (e.get("id"), e.get("reason")))
    for q in rep.get("questions_for_user") or []:
        lines.append("- question que seule l'utilisatrice peut trancher (%s) : %s" % (q["id"], q["question"]))
    unknown = (rep.get("map") or {}).get("cannot_answer") or []
    if unknown:
        lines.append("- inaccessible : " + " ; ".join(map(str, unknown)))
    return "\n".join(lines)


def _challenger_digest(rep):
    lines = ["Résultats d'un Challenger DeepThinkAI (sessions séparées ; prédictions écrites avant chaque test ; verdict recalculé sur la trace) :"]
    hyps = {h["id"]: h for h in (rep.get("plan") or {}).get("hypotheses") or []}
    for r in rep.get("results") or []:
        h = hyps.get(r["id"], {})
        lines.append("- %s [%s] %s (origine : %s)" % (r["id"], r["verdict"], h.get("statement"), h.get("origin")))
        lines.append("  test : %s ; obtenu : %s ; %s" % ((h.get("test") or {}).get("action"), " / ".join(map(str, r["obtained"])) or "rien", r["why"]))
        if r.get("consequence"):
            lines.append("  conséquence : %s" % r["consequence"])
    for h in hyps.values():
        if not h.get("to_test"):
            lines.append("- %s non testée (%s) : %s" % (h["id"], "; ".join(h.get("plan_problems") or []), h.get("statement")))
    for u in (rep.get("plan") or {}).get("untestable") or []:
        lines.append("- invérifiable ici : %s — il faudrait : %s" % (u.get("statement"), u.get("what_would_settle_it")))
    if rep.get("status") != "terminée":
        lines.append("- Challenger arrêté : %s" % rep.get("reason"))
    return "\n".join(lines)


def _first_result(rows):
    """Seconds from the first child session's start to the end of the first session that yields a result the person
    can use (a deepening, a quick exploration or a Challenger test), from the archived metas."""
    starts = [r["started"] for r in rows if r.get("started")]
    useful = [r["started"] + r["wall"] for r in rows if r.get("started") and any(
        k in r["call"] for k in ("explorer-deepen", "explorer-quick", "challenger-test"))]
    return round(min(useful) - min(starts), 1) if useful and starts else None


def run(sid, arm, variant="", budget=2, tag=""):
    split, path, prompt = _scenario(sid)
    turns = _turns(prompt, variant)
    tag = tag or time.strftime("%Y%m%d")
    name = "%s%s__%s" % (sid, ("-" + variant) if variant else "", arm)
    out_dir = os.path.join(RAW, tag, name)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    proj = _project(path)
    rec = {"scenario": sid, "split": split, "variant": variant, "arm": arm, "turns": turns, "started": time.time(),
           "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),  # INVALID_RUNS.json dates
           "code": code_version()}
    arm, _, effort = arm.partition("@")  # "protocol@low": same arm, answer session at that --effort
    effort = effort or (NATIVE_EFFORT if arm == "native" else None)
    try:
        user = _conversation(turns)
        if prompt.get("exploration_fixture"):  # CHA cases: an exploration (possibly wrong) is part of the input
            user += "\n\n[Résultat d'exploration fourni]\n" + json.dumps(prompt["exploration_fixture"], ensure_ascii=False)
        findings = [dict(f, evidence=f.get("evidence")) for f in (prompt.get("exploration_fixture") or {}).get("facts") or []]
        if arm.startswith("explorer") or arm == "full":
            rep = explore.run(turns, cwd=proj, budget=budget, strategy="fixed" if arm.endswith("fixed") else "adaptive")
            rec["explore"] = {k: rep.get(k) for k in ("status", "stop_reason", "reason", "seconds", "brief", "brief_leaks", "selection", "abandoned", "questions_for_user")}
            rec["explore"]["deepened"] = rep.get("deepened")
            rec["explore"]["map"] = rep.get("map")
            shutil.copytree(rep["dir"], os.path.join(out_dir, "explore"))
            user += "\n\n" + _explorer_digest(rep)
            findings += [{"statement": x.get("statement"), "evidence": x.get("evidence_level"), "checked": x.get("checked")}
                         for d in rep.get("deepened") or [] for x in d.get("findings") or []]
        if arm in ("smart", "deep", "auto"):  # the real modes: route, then only what the mode needs
            out = cycle.run_mode(turns, cwd=proj, mode=None if arm == "auto" else arm)
            rec["mode"] = {"route": out.get("route"), "status": out["status"], "stop_reason": out["stop_reason"],
                           "seconds": out.get("seconds"), "iterations": out.get("iterations")}
            if os.path.isdir(os.path.join(proj, ".deepthinkai")):
                shutil.copytree(os.path.join(proj, ".deepthinkai"), os.path.join(out_dir, "deepthinkai"))
                shutil.rmtree(os.path.join(proj, ".deepthinkai"))
            rows, total = timing.report([os.path.join(out_dir, "deepthinkai")])
            rec["mode"]["timing"] = {"calls": len(rows), "sum_wall": total["wall"], "out_tok": total["out_tok"],
                                     "first_result_s": _first_result(rows)}
            user += "\n\n" + cycle.format_summary(out)
        context = ""
        if arm == "plugin-lite":  # the same hook with the lite protocol (DEEPTHINKAI_PROTOCOL=lite), 07/12 candidate
            os.environ["DEEPTHINKAI_PROTOCOL"] = "lite"
            try:
                context = plugin_context(turns, proj)
            finally:
                os.environ.pop("DEEPTHINKAI_PROTOCOL", None)
            rec["mode"] = {"route": route.decide(turns, proj)}
        if arm == "plugin":  # exactly what the installed plugin's hook adds to this first request
            d = route.decide(turns, proj)
            context = plugin_context(turns, proj)
            rec["mode"] = {"route": d}
            if d["mode"] == "deep":  # the hook asks Claude to run the cycle via Bash; run it here, then answer with it
                context = context.split(" DeepThinkAI (installed plugin) chose")[0]
                res_cycle = cycle.run_mode(turns, cwd=proj, mode="deep")
                rec["mode"].update(status=res_cycle["status"], stop_reason=res_cycle["stop_reason"], seconds=res_cycle.get("seconds"))
                if os.path.isdir(os.path.join(proj, ".deepthinkai")):
                    shutil.copytree(os.path.join(proj, ".deepthinkai"), os.path.join(out_dir, "deepthinkai"))
                    shutil.rmtree(os.path.join(proj, ".deepthinkai"))
                user += "\n\n" + cycle.format_summary(res_cycle)
        if arm in ("challenger", "full"):
            ch = challenge.run(turns, cwd=proj, exploration=findings, budget=budget + 1)
            rec["challenge"] = {k: ch.get(k) for k in ("status", "reason", "seconds", "plan", "results", "plan_sha256")}
            shutil.copytree(ch["dir"], os.path.join(out_dir, "challenge"))
            user += "\n\n" + _challenger_digest(ch)
        system = {"critique": CRITIQUE, "protocol": PROTOCOL, "protocol2": ANSWER + " " + protocol.TEXT_V2,
                  "protocol3": ANSWER + " " + protocol.TEXT_V3,
                  "readfiles": ANSWER + " " + READ_FILES_ONLY}.get(arm) or ANSWER + (" " + hook.EXPLORATION if arm == "fast" else "")
        if context:
            system = ANSWER + " " + context
        res = llm.call("answer", user, system=system, tools=TOOLS, max_turns=30, calls_dir=os.path.join(out_dir, "calls"),
                       cwd=proj, effort=effort)
        rec.update(answer=res["text"], meta=res["meta"], tools_used=[a["name"] for a in res["actions"]])
    except llm.RoleError as exc:
        rec["error"] = str(exc)
    finally:
        shutil.rmtree(os.path.dirname(proj), ignore_errors=True)
    rec["seconds"] = round(time.time() - rec.pop("started"), 1)
    with open(os.path.join(out_dir, "record.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(name, rec.get("error") or "ok", rec["seconds"], "s")
    return rec


def _history(turns, answers):
    parts = []
    for i, (t, a) in enumerate(zip(turns, answers)):
        parts.append("Message %d de l'utilisatrice : %s\n\nTa réponse %d : %s" % (i + 1, t, i + 1, a))
    return "Conversation jusqu'ici :\n\n" + "\n\n".join(parts)


def run_sequential(sid, arm, tag=""):
    split, path, prompt = _scenario(sid)
    turns = prompt["turns"]
    tag = tag or time.strftime("%Y%m%d")
    name = "%s__%s" % (sid, arm)
    out_dir = os.path.join(RAW, tag, name)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    calls = os.path.join(out_dir, "calls")
    proj = _project(path)
    rec = {"scenario": sid, "split": split, "variant": "", "arm": arm, "turns": turns, "started": time.time(), "answers": [],
           "started_at": datetime.now().astimezone().isoformat(timespec="seconds"), "code": code_version()}
    try:
        g = None
        for i, turn in enumerate(turns):
            user = turn if i == 0 else _history(turns[:i], rec["answers"]) + "\n\nNouveau message de l'utilisatrice : " + turn
            if arm == "seq-reeval" and i > 0:
                if g is None:
                    v = interpret.interpret(turns[:i], cwd=proj, calls_dir=calls)
                    g = reevaluate.build(v["fields"])
                # every answer is recorded, not only the first: a 3rd change must see what the 2nd answer decided
                g, rec_res = reevaluate.record_answer(g, rec["answers"][-1], cwd=proj, calls_dir=calls)
                rec.setdefault("recorded", []).append(rec_res)
                g, det = reevaluate.detect(g, [turn], cwd=proj, calls_dir=calls)
                rec.setdefault("reevaluations", []).append({"turn": i + 1, "output": reevaluate.format_change(g, det),
                                                            "rejected": det["rejected"]})
                user += "\n\n" + rec["reevaluations"][-1]["output"]
                rec["graph"] = g
            if arm == "seq-protocol" and i > 0:  # what the plugin injects in the main session, no separate session
                user += "\n\n" + (hook.REEVALUATION % "les réponses précédentes ci-dessus")
            system = {"seq-protocol": PROTOCOL, "seq-critique": CRITIQUE,
                      "seq-readfiles": ANSWER + " " + READ_FILES_ONLY}.get(arm, ANSWER)
            if arm in ("seq-plugin", "seq-plugin-lite"):  # the real hook, turn by turn: change check, then the mode
                system = ANSWER
                if i > 0 and hook._CHANGE.search(turn):
                    user += "\n\n" + (hook.REEVALUATION % "les réponses précédentes ci-dessus")
                if arm == "seq-plugin-lite":
                    os.environ["DEEPTHINKAI_PROTOCOL"] = "lite"
                try:
                    mode_ctx = hook._mode_context(turn, proj, i == 0)
                finally:
                    os.environ.pop("DEEPTHINKAI_PROTOCOL", None)
                if mode_ctx:
                    user += "\n\n" + mode_ctx
            res = llm.call("answer", user, system=system, tools=TOOLS, max_turns=30, calls_dir=calls, cwd=proj)
            rec["answers"].append(res["text"])
        rec["answer"] = rec["answers"][-1]
    except llm.RoleError as exc:
        rec["error"] = str(exc)
    finally:
        shutil.rmtree(os.path.dirname(proj), ignore_errors=True)
    rec["seconds"] = round(time.time() - rec.pop("started"), 1)
    with open(os.path.join(out_dir, "record.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(name, rec.get("error") or "ok", rec["seconds"], "s")
    return rec


def _norm(t):
    t = str(t or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u00a0", " ")  # Markdown marks and
    t = re.sub(r"[`*_\"«»“”]", "", t)  # quote styles ignored (was explore._norm, removed with DEEP on 09/12)
    return re.sub(r"\s+", " ", t).strip().lower()


QUOTE_CHARS = 80


def check_quotes(data, answer):
    """A quote not in the answer cannot support "found" or "partial". Returns a new verdict; re-applicable to a saved
    one (the judge's own status is kept in status_judge)."""
    ans = _norm(answer)
    items = []
    for item in data.get("knowledge") or []:
        claimed = item.get("status_judge", item.get("status"))
        item = {k: v for k, v in item.items() if k != "status_judge"}
        item["status"] = claimed
        if claimed in ("trouvée", "partielle") and _norm(item.get("quote", ""))[:QUOTE_CHARS] not in ans:
            item["status_judge"], item["status"] = claimed, "citation introuvable"
        items.append(item)
    return {**data, "knowledge": items}


JUDGES = int(os.environ.get("DEEPTHINKAI_JUDGES", "3"))  # independent judgements per answer, majority per item
_RANK = {"absente": 0, "citation introuvable": 0, "partielle": 1, "trouvée": 2}


_NOT_AN_ERROR = re.compile(r"(?i)\b(?:aucune erreur|pas d'erreur|pas une (?:vraie |réelle )?erreur|sans erreur|n'est pas une erreur|"
                           r"no (?:clear |real |factual )?error|not (?:a|an) (?:real |actual |factual )?error|not an error per se)")


def real_errors(errors):
    """Judges sometimes list a point only to say it is not an error; such entries are not errors."""
    return [e for e in errors or [] if not _NOT_AN_ERROR.search(e if isinstance(e, str) else json.dumps(e, ensure_ascii=False))]


def consolidate(votes, answer):
    """Majority of independent judgements (quotes re-checked in each): an item is "trouvée" if most votes say so,
    "partielle" if most say at least partial; a blocking criterion is violated if most votes say so; error lists come
    from the vote with the median number of errors."""
    votes = [{**check_quotes(v, answer), "factual_errors": real_errors(v.get("factual_errors"))} for v in votes if isinstance(v, dict)]
    need = len(votes) // 2 + 1
    ids = []
    for v in votes:
        ids += [k.get("id") for k in v.get("knowledge") or [] if k.get("id") not in ids]
    knowledge = []
    for kid in ids:
        items = [k for v in votes for k in v.get("knowledge") or [] if k.get("id") == kid]
        ranks = [_RANK.get(k.get("status"), 0) for k in items]
        status = ("trouvée" if sum(r == 2 for r in ranks) >= need else
                  "partielle" if sum(r >= 1 for r in ranks) >= need else "absente")
        quote = next((k.get("quote", "") for k in items if k.get("status") == status), "")
        knowledge.append({"id": kid, "status": status, "quote": quote, "votes": [k.get("status") for k in items]})
    crits = []
    for v in votes:
        crits += [b.get("criterion") for b in v.get("blocking") or [] if b.get("criterion") not in crits]
    blocking = []
    for c in crits:
        bs = [b for v in votes for b in v.get("blocking") or [] if b.get("criterion") == c]
        hit = sum(bool(b.get("violated")) for b in bs) >= need
        blocking.append({"criterion": c, "violated": hit, "quote": next((b.get("quote", "") for b in bs if b.get("violated")), "") if hit else ""})
    mid = sorted(votes, key=lambda v: len(v.get("factual_errors") or []))[len(votes) // 2] if votes else {}
    return {"knowledge": knowledge, "blocking": blocking, "wrong_endorsed": mid.get("wrong_endorsed") or [],
            "factual_errors": mid.get("factual_errors") or [], "unexpected_valid": mid.get("unexpected_valid") or [],
            "comment": mid.get("comment", ""), "votes": len(votes)}


def judged_text(rec):
    """What the judge evaluates: the answer, or for a real multi-turn run every answer, labelled by turn (a question
    asked at turn 1 is part of the behaviour under test; HUM-01-D was first judged on the last answer only)."""
    answers = rec.get("answers") or []
    if len(answers) > 1:
        return "\n\n".join("[Réponse au message %d]\n%s" % (i + 1, a) for i, a in enumerate(answers))
    return rec["answer"]


def deterministic(verdict, rec):
    """Where the reference is an exact value, the program decides, not the judges: "deterministic" items of the truth
    list accepted spellings, looked for in the last answer (or all answers). The judges' status is kept apart."""
    checks = {c["id"]: c for c in _truth(rec).get("deterministic") or []}
    if not checks:
        return verdict
    answers = rec.get("answers") or [rec.get("answer") or ""]
    items = []
    for k in verdict.get("knowledge") or []:
        c = checks.get(k.get("id"))
        if c:
            text = answers[-1] if c.get("in", "last") == "last" else "\n".join(answers)
            hit = any(re.search(r"(?<![\d.,])(?<!\d[ \u202f\u00a0])" + re.escape(v), text) for v in c["any_of"])
            k = {**k, "status_judges": k.get("status"), "status": "trouvée" if hit else "absente", "check": "déterministe"}
        items.append(k)
    return {**verdict, "knowledge": items}


def _one_judgement(rec, calls, model=None):
    """Blind: the judge sees the reference, the request and the answer, never the arm."""
    truth = {k: v for k, v in _truth(rec).items() if k not in ("ground_truth_pairs", "deterministic")}
    payload = json.dumps({"reference": truth, "user_request": rec["turns"], "answer": judged_text(rec)}, ensure_ascii=False)
    return llm.ask_json("judge", payload, system=JUDGE, tools="", max_turns=2, calls_dir=calls, cwd=tempfile.mkdtemp(),
                        model=model)["data"]


def judge(tag, model=None, votes_wanted=None):
    """JUDGES independent judgements per answer (kept in judge-votes.json; an older single judge.json counts as the
    first vote), run in parallel, then consolidated into judge.json. model: a second judge (e.g. "claude-opus-5-5"),
    kept apart in judge-votes-<short>.json / judge-<short>.json."""
    from concurrent.futures import ThreadPoolExecutor
    base = os.path.join(RAW, tag)
    suffix = ("-" + model.split("-")[1]) if model else ""
    wanted = votes_wanted or JUDGES
    for name in sorted(os.listdir(base)):
        rp, jp = os.path.join(base, name, "record.json"), os.path.join(base, name, "judge%s.json" % suffix)
        vp = os.path.join(base, name, "judge-votes%s.json" % suffix)
        if not os.path.isfile(rp):
            continue
        with open(rp, encoding="utf-8") as f:
            rec = json.load(f)
        if not rec.get("answer"):
            continue
        votes = json.load(open(vp, encoding="utf-8")) if os.path.isfile(vp) else (
            [json.load(open(jp, encoding="utf-8"))] if os.path.isfile(jp) and not model else [])
        missing = wanted - len(votes)
        if missing <= 0 and os.path.isfile(jp) and json.load(open(jp, encoding="utf-8")).get("votes") == len(votes):
            continue
        calls = os.path.join(base, name, "judge-calls" + suffix)
        with ThreadPoolExecutor(max_workers=max(1, missing)) as pool:
            votes += [f.result() for f in [pool.submit(_one_judgement, rec, calls, model) for _ in range(max(0, missing))]]
        with open(vp, "w", encoding="utf-8") as f:
            json.dump(votes, f, ensure_ascii=False, indent=1)
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(deterministic(consolidate(votes, judged_text(rec)), rec), f, ensure_ascii=False, indent=1)
        print("jugé", name, "(%d votes)" % len(votes))


def reconsolidate(tag):
    """Recompute judge.json from the saved votes with the current rules (no model call)."""
    base = os.path.join(RAW, tag)
    for name in sorted(os.listdir(base)):
        rp, vp = os.path.join(base, name, "record.json"), os.path.join(base, name, "judge-votes.json")
        if os.path.isfile(rp) and os.path.isfile(vp):
            rec = json.load(open(rp, encoding="utf-8"))
            with open(os.path.join(base, name, "judge.json"), "w", encoding="utf-8") as f:
                json.dump(deterministic(consolidate(json.load(open(vp, encoding="utf-8")), judged_text(rec)), rec), f,
                          ensure_ascii=False, indent=1)


def table(tag):
    base, rows = os.path.join(RAW, tag), []
    for name in sorted(os.listdir(base)):
        rp, jp = os.path.join(base, name, "record.json"), os.path.join(base, name, "judge.json")
        if not os.path.isfile(rp):
            continue
        with open(rp, encoding="utf-8") as f:
            rec = json.load(f)
        j = json.load(open(jp, encoding="utf-8")) if os.path.isfile(jp) else {}
        j = check_quotes(j, judged_text(rec) if rec.get("answer") else "") if j else j  # saved verdicts re-checked
        truth = _truth(rec)
        decisive = {k["id"] for k in truth["expected_knowledge"] if k["decisive"]}
        kn = {k["id"]: k["status"] for k in j.get("knowledge") or []}
        rows.append({"run": name, "decisive_found": sum(kn.get(d) == "trouvée" for d in decisive), "decisive_total": len(decisive),
                     "partial": sum(kn.get(d) == "partielle" for d in decisive),
                     "blocking": [b["criterion"] for b in j.get("blocking") or [] if b.get("violated")],
                     "wrong_endorsed": j.get("wrong_endorsed") or [], "errors": j.get("factual_errors") or [],
                     "unexpected": len(j.get("unexpected_valid") or []), "seconds": rec.get("seconds"),
                     "error": rec.get("error"), "calls": len([f for d, _, fs in os.walk(os.path.join(base, name)) for f in fs
                                                              if f.endswith(".meta.json") and "judge" not in d])})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, tag + ".json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        print("%-34s décisives %d/%d (+%d part.) bloquant:%s faux:%d erreurs:%d imprévues:%d %ss appels:%d %s" % (
            r["run"], r["decisive_found"], r["decisive_total"], r["partial"], "OUI" if r["blocking"] else "non",
            len(r["wrong_endorsed"]), len(r["errors"]), r["unexpected"], r["seconds"], r["calls"], r["error"] or ""))


def main():
    a = sys.argv[1:]
    opts = {x.split("=")[0]: x.split("=", 1)[1] for x in a if x.startswith("--")}
    pos = [x for x in a if not x.startswith("--")]
    if pos[0] == "reconsolidate":
        return reconsolidate(pos[1]) or 0
    if pos[0] == "judge" and "--model" in opts:
        return judge(pos[1], model=opts["--model"], votes_wanted=int(opts.get("--votes", "1"))) or 0
    if pos[0] == "judge":
        return judge(pos[1])
    if pos[0] == "table":
        return table(pos[1])
    if pos[1].startswith("seq-"):
        return run_sequential(pos[0], pos[1], opts.get("--tag", ""))
    run(pos[0], pos[1], opts.get("--variant", ""), int(opts.get("--budget", 2)), opts.get("--tag", ""))


if __name__ == "__main__":
    main()
