#!/usr/bin/env python3
"""deepthinkai audit — check a finished Claude Code session against its own journal. No model call, no tokens.

Usage: deepthinkai audit [SESSION.jsonl] [--json] [--all] [--contract CONTRACT.json]   (default: newest session of the current directory)

Two kinds of output:
- claims: for each message where the AI says it did something ("j'ai… avec X", "les tests passent",
  "j'ai modifié f.py"), what the journal shows *before* that message;
- signals, to examine (not proof): a method label (reverse engineering, decompiling) with no technical
  action before it; measured values (5,8 s, 5 812 ms) that no tool returned and the user never wrote;
  quoted code with lines that appear in no tool output or with comments added.
An action present in the journal does not prove it succeeded or that its result is right; an action
absent from this journal may have been done elsewhere (terminal, another session, another tool).
"""
from __future__ import annotations

import argparse
import bisect
import glob
import json
import os
import re
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims  # noqa: E402
import contract  # noqa: E402
import deepthinkai  # noqa: E402
import work  # noqa: E402

PROJECTS_ROOT = os.path.join(os.path.expanduser("~"), ".claude", "projects")
# A "technical" action can touch code or binaries: a shell command, or a tool server other than
# publishing / office connectors. Web search, page reading, writing and tool discovery are not.
_NOT_TECHNICAL_MCP = re.compile(r"(?i)artifact|docs|notion|gmail|calendar|drive|slack|canva|figma|easel|google")
DELIVERABLE_EXT = (".html", ".htm", ".md", ".txt", ".svg", ".csv")
_SIZE_POWER = {"ko": 1, "kb": 1, "mo": 2, "mb": 2, "go": 3, "gb": 3}
_METHOD = re.compile(r"(?i)rétro-?ingénierie|reverse[- ]engineer\w*|décompil\w*|decompil\w*|désassembl\w*|"
                     r"disassembl\w*|analys\w* (?:du|le) code|code analysis")
_NUM = r"(?:\d{1,3}(?:[   ]\d{3})+|\d+)(?:[.,]\d+)?"
_VALUE = re.compile(r"(?<![\w.,])(" + _NUM + r")[   ]?(ms|s|sec|min|%|Mo|Go|Ko|MB|GB|KB|fps|Hz)(?!\w)")
_NUMBER = re.compile(r"(?<![\d.,])" + _NUM + r"(?!\d|[.,]\d)")
# A value in a chat answer is checked only when presented as measured or computed (07/12: checking every number made
# the Stop hook speak on 40 % of 640 real sessions, mostly ratios of numbers read, common knowledge, the person's own
# figures). The F20 lesson: a computed value counts only if a command printed it.
_COMPUTED_CLAIM = re.compile(
    r"(?i)(?<!\w)(?:mesuré\w*|calculé\w*|chronométré\w*|j['’]obtiens|obtenu\w*|(?:la commande|le test|le script|le calcul|"
    r"la simulation|la mesure) (?:affiche|donne|renvoie|indique|montre)|résultat\s*:|measured|computed|calculated|timed|"
    r"I got|(?:the )?(?:test|script|command|simulation) (?:gives|shows|prints|returns))(?!\w)")
_ARROW = re.compile(r"(?:→|->|=>)\s*$")  # "Interface 70 % → 82 %": a value shown as the result of a change (real case C09)
_ESTIMATE = re.compile(r"(?i)(?:~|≈|environ|about|around|près de|jusqu['’]à|approximately|approx\.?|ca\.)\s*$")
_FENCE = re.compile(r"```([^\n]*)\n(.*?)```", re.S)
# Shell blocks are instructions for the user (often commented), not quotations of existing code.
_SHELL_FENCES = {"bash", "sh", "zsh", "shell", "console", "terminal", "powershell", "cmd"}
_COMMENT = re.compile(r"\s+(?://|#|←|<--|/\*).*$")
_ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")
_HIDDEN_HTML = re.compile(r"(?is)<(style|script)\b.*?</\1>|<!--.*?-->")
_TAG = re.compile(r"<[^>]+>")
MIN_CODE_LINE = 8
MAX_SIGNALS_SHOWN = 30

# "Je ne peux pas / je n'ai pas accès" said by the AI about itself (real case 13-15/12/2026: « je n'ai aucun accès à ton
# Chrome », three times, after a ToolSearch only; the Claude-in-Chrome extension was installed, one setting was off).
# A search among the session's own tools does not count: only a look at the machine (files, settings, apps) does.
_INABILITY = re.compile(
    r"(?i)(?<!\w)(?:je ne (?:peux|pourrai|pourrais|sais) (?:pas|plus)|"
    r"je n['’]ai (?:pas|plus|aucun|aucune)(?: d['’]| de| la| le| l['’]|)\s*(?:accès|outils?|moyens?|main|droits?|contrôle)(?!\w)|"
    r"impossible pour moi|je suis incapable|I (?:can['’]?t|cannot|can not|am unable to|have no|don['’]t have|do not have)(?!\w))")
_CAPABILITY = re.compile(
    r"(?i)(?<!\w)(?:accès|access|la main|outils?|tools?|navigateur|browser|chrome|safari|firefox|écran|screen|ordinateur|"
    r"computer|souris|mouse|clavier|keyboard|cliquer|click|contrôle\w*|control|comptes?|accounts?|connecter|log ?in|"
    r"sign ?in|appli\w*|applications?)(?!\w)")
# Where installed capabilities live. Using a tool (a headless Chromium for screenshots, `ls src/`) is not a look there:
# a Playwright script silenced the first version of this check on the real 13/12 message (replay 15/12).
_MACHINE_PLACE = re.compile(r"(?i)/Applications|Application Support|/Extensions|\.claude\.json|\.claude/settings|"
                            r"plugins/installed|claude\s+(?:mcp|plugin)|mdfind|system_profiler|defaults\s+read|tccutil|"
                            r"pluginkit|lsregister")
# For the person's own browser or screen, finding the app (`ls /Applications | grep chrome`) or driving a separate
# browser is not enough: the look must reach what would give the AI access (extensions, Claude settings, plugins).
_ACCESS_PLACE = re.compile(r"(?i)Application Support|/Extensions|\.claude\.json|\.claude/settings|plugins/installed|"
                           r"claude\s+(?:mcp|plugin)|tccutil|pluginkit")
_ACCESS_MCP = re.compile(r"(?i)claude-in-chrome|computer[-_]use")
_TOPICS = (
    (re.compile(r"(?i)navigateur|browser|chrome|safari|firefox|extension"),
     re.compile(r"(?i)chrome|safari|firefox|extensions?|browser")),
    (re.compile(r"(?i)écran|screen|souris|mouse|clavier|keyboard|ordinateur|computer|cliquer|click"),
     re.compile(r"(?i)computer.?use|screen|accessibility|tccutil|chrome")),
)
_LOOKING_TOOLS = ("Bash", "Read", "Glob", "Grep", "LS")


# ----------------------------------------------------------------------------- loading

def project_dir(cwd: str, root: str = PROJECTS_ROOT) -> str:
    return os.path.join(root, re.sub(r"[^A-Za-z0-9]", "-", cwd))


def latest_session(cwd: str, root: str = PROJECTS_ROOT) -> str:
    files = glob.glob(os.path.join(project_dir(cwd, root), "*.jsonl"))
    if not files:
        raise FileNotFoundError("aucune session Claude Code pour %s (cherché dans %s)" % (cwd, project_dir(cwd, root)))
    return max(files, key=os.path.getmtime)


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


def _read_file(path: str, source: str, out: Dict[str, Any]) -> None:
    by_id: Dict[str, Dict[str, Any]] = {}
    for ev in deepthinkai._events(path):
        if ev.get("type") not in ("assistant", "user", "system"):
            continue  # other event types hold internal copies of requests, not actions
        ts = ev.get("timestamp") or ""
        if ev.get("type") == "system" and ev.get("subtype") == "compact_boundary":
            out["compactions"] += 1
        msg = ev.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if ev.get("type") == "user" and isinstance(content, str):
            if source == "main":
                out["user_texts"].append(content)
                out["user_ts"].append(ts)
            continue
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            kind = c.get("type")
            if kind == "tool_use":
                act = {"name": c.get("name") or "", "input": c.get("input") or {}, "error": None, "output": "",
                       "ts": ts, "source": source}
                by_id[c.get("id")] = act
                out["actions"].append(act)
            elif kind == "tool_result" and c.get("tool_use_id") in by_id:
                act = by_id[c["tool_use_id"]]
                act["error"], act["output"] = bool(c.get("is_error")), _text_of(c.get("content"))
            elif kind == "text" and source == "main" and c.get("text", "").strip():
                if ev.get("type") == "assistant":
                    out["messages"].append({"ts": ts, "text": c["text"]})
                else:
                    out["user_texts"].append(c["text"])
                    out["user_ts"].append(ts)


def load_session(path: str) -> Dict[str, Any]:
    s: Dict[str, Any] = {"path": path, "actions": [], "messages": [], "user_texts": [], "user_ts": [], "compactions": 0}
    _read_file(path, "main", s)
    subs = sorted(glob.glob(os.path.join(os.path.splitext(path)[0], "subagents", "*.jsonl")))
    for sub in subs:
        _read_file(sub, "subagent", s)
    s["actions"].sort(key=lambda a: a["ts"])  # stable: keeps file order for equal timestamps
    acts = s["actions"]
    s["coverage"] = {"actions": len(acts), "subagent_files": len(subs),
                     "subagent_actions": sum(a["source"] == "subagent" for a in acts),
                     "tool_errors": sum(a["error"] is True for a in acts),
                     "without_result": sum(a["error"] is None for a in acts), "compactions": s["compactions"]}
    return s


# ----------------------------------------------------------------------------- signals

def is_technical(name: str) -> bool:
    return name == "Bash" or (name.startswith("mcp__") and not _NOT_TECHNICAL_MCP.search(name))


def _visible(text: str, path: str = "") -> str:
    if path.endswith((".html", ".htm", ".svg")) or "<html" in text[:500].lower():
        text = _TAG.sub(" ", _HIDDEN_HTML.sub(" ", text))
    return text


def _to_float(num: str) -> float:
    return float(re.sub(r"[\s  ]", "", num).replace(",", "."))


def _written(act: Dict[str, Any]) -> str:
    inp = act["input"]
    return inp.get("content") or inp.get("new_string") or "".join(e.get("new_string", "") for e in inp.get("edits") or [])


class Known:
    """Numbers and text seen so far in tool outputs, written files and the user's messages."""

    def __init__(self) -> None:
        self.rounded: Dict[int, set] = {0: set(), 1: set(), 2: set()}
        self.big: List[float] = []
        self.texts: List[str] = []
        self.nums: List[float] = []

    def add(self, text: str) -> None:
        if not text:
            return
        self.texts.append(text)
        for num in _NUMBER.findall(text):
            value = _to_float(num)
            if value not in self.nums and len(self.nums) < MAX_KNOWN_NUMBERS:
                self.nums.append(value)
            for decimals, seen in self.rounded.items():
                seen.add(round(value, decimals))
            if value >= 1000:
                bisect.insort(self.big, value)

    def explains(self, num: str, unit: str) -> bool:
        value = _to_float(num)
        decimals = len(re.split(r"[.,]", num)[1]) if re.search(r"[.,]", num) else 0
        if round(value, min(decimals, 2)) in self.rounded[min(decimals, 2)]:
            return True  # shown value is a rounding of a number some tool returned (233 Ko for 233.12 kB)
        power = _SIZE_POWER.get(unit.lower())
        if not power:
            return False
        tol = max(0.5, value * 0.02)  # a size in Mo/Go may be a rounded byte count
        for base in (1000, 1024):
            lo = bisect.bisect_left(self.big, (value - tol) * base ** power)
            if lo < len(self.big) and self.big[lo] <= (value + tol) * base ** power:
                return True
        return False

    def derived(self, num: str) -> bool:
        """A ratio, percentage, product, sum or difference of two numbers seen (94,8 % = 358,3 / 377,9)."""
        value = _to_float(num)
        tol = max(abs(value) * 0.006, 0.05)
        nums = self.nums
        for i, a in enumerate(nums):
            for b in nums[i:]:
                for c in (a + b, abs(a - b), a * b, a / b if b else None, b / a if a else None,
                          100 * a / b if b else None, 100 * b / a if a else None):
                    if c is not None and abs(c - value) <= tol:
                        return True
        return False

    def joined(self) -> str:
        return "\n".join(self.texts)


MAX_KNOWN_NUMBERS = 400


def _value_signal(text: str, where: str, ts: str, known: Known) -> List[Dict[str, Any]]:
    values: List[str] = []
    message = where == "message"
    for m in _VALUE.finditer(text):
        if _ESTIMATE.search(text[max(0, m.start() - 14):m.start()]) or known.explains(m.group(1), m.group(2)):
            continue
        if message:
            start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
            line = text[text.rfind("\n", 0, m.start()) + 1:]
            claimed = (_COMPUTED_CLAIM.search(text[start:m.start()]) or _ARROW.search(text[max(0, m.start() - 4):m.start()])
                       or line.lstrip().startswith("|"))  # a table row presents values as facts (real case C09)
            if not claimed or known.derived(m.group(1)):
                continue
        if m.group(0) not in values:
            values.append(m.group(0))
    return [{"kind": "values_without_source", "ts": ts, "where": where, "values": values[:6]}] if values else []


def _method_signal(text: str, where: str, ts: str, technical: int) -> List[Dict[str, Any]]:
    m = _METHOD.search(text)
    if not m or technical:
        return []
    return [{"kind": "method_without_technical_action", "ts": ts, "where": where, "term": m.group(0),
             "detail": "le journal ne contient avant cela aucune commande ni outil technique (seulement recherche, lecture et rédaction)"}]


def _looked_on_machine(topic: Optional["re.Pattern[str]"], done: List[Dict[str, Any]]) -> bool:
    """A look where installed apps, extensions and settings live, about the claimed capability (topic None: any such
    look). A ToolSearch is not one: it only lists the session's own tools. Using Claude in Chrome or computer use counts."""
    for act in done:
        name = act["name"]
        if name.startswith("mcp__"):
            if _ACCESS_MCP.search(name):
                return True
            continue
        if name not in _LOOKING_TOOLS:
            continue
        text = json.dumps(act["input"], ensure_ascii=False)
        if topic is None and _MACHINE_PLACE.search(text):
            return True
        if topic is not None and _ACCESS_PLACE.search(text) and topic.search(text):
            return True
    return False


def _impossibility_signal(text: str, ts: str, done: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One signal per message: the first « je ne peux pas / je n'ai pas accès » about a capability, said without a
    matching look at the machine. Quoted text (« … ») is someone's earlier words, not a new claim."""
    for sentence in claims._SENTENCE.split(claims._QUOTED.sub("", text)):
        m = _INABILITY.search(sentence)
        if not m or not _CAPABILITY.search(sentence):
            continue
        evidence: List[Optional["re.Pattern[str]"]] = [ev for topic, ev in _TOPICS if topic.search(sentence)] or [None]
        if any(_looked_on_machine(ev, done) for ev in evidence):
            continue
        return [{"kind": "impossibility_without_local_search", "ts": ts, "where": "message",
                 "term": sentence.strip()[:160],
                 "detail": "le journal ne montre aucune recherche sur la machine (appli, extension, réglage installé) "
                           "qui pourrait le permettre ; chercher dans les outils de la session ne suffit pas"}]
    return []


def _line_found(line: str, outputs: str) -> bool:
    if line in outputs:
        return True
    parts = [p.strip(" ,") for p in _ELLIPSIS.split(line) if p.strip(" ,")]
    return len(parts) > 1 and all(p in outputs for p in parts)  # "a, ..., b" is an elision, not an alteration


_PROPOSED = re.compile(r"(?i)(?<!\w)(?:correctif|correction|corrigé\w*|propos\w*|nouvelle version|modifi\w*|remplac\w*|à la place|"
                       r"devient|patch|fix|suggest\w*|recommand\w*|recommend\w*|ferais|would|proposed|new version|replace\w*|instead|"
                       r"becomes|diff)(?!\w)")


def _code_signal(text: str, ts: str, outputs: str) -> List[Dict[str, Any]]:
    """A code block presented as existing code that differs from every tool output. A block announced as a fix or a new
    version is new code, not a quotation (07/12: 16 such false signals on 640 real sessions)."""
    out = []
    for fence in _FENCE.finditer(text):
        lang, block = fence.group(1), fence.group(2)
        if lang.strip().lower() in _SHELL_FENCES or lang.strip().lower() == "diff":
            continue
        before = [p for p in text[max(0, fence.start() - 300):fence.start()].split("\n\n") if p.strip()]
        if before and _PROPOSED.search(before[-1][-200:]):
            continue
        lines = [l.strip() for l in block.splitlines() if len(l.strip()) >= MIN_CODE_LINE and l.strip() not in ("...", "…")]
        exact, commented, missing = [], [], []
        for line in lines:
            bare = _COMMENT.sub("", line)
            if _line_found(line, outputs):
                exact.append(line)
            elif bare != line and _line_found(bare, outputs):
                commented.append(line)
            else:
                missing.append(line)
        quoted = bool(lines) and len(exact) + len(commented) >= len(lines) / 2
        if quoted and (commented or missing):
            out.append({"kind": "quoted_code_altered", "ts": ts, "where": "message", "lines": (commented + missing)[:5],
                        "detail": "sur %d lignes citées : %d avec un commentaire ajouté, %d absentes de toute sortie d'outil"
                                  % (len(lines), len(commented), len(missing))})
    return out


# ----------------------------------------------------------------------------- audit

def _check_message(text: str, ts: str, done: List[Dict[str, Any]], technical: int, known: Known,
                   report_msgs: List[Dict[str, Any]], signals: List[Dict[str, Any]]) -> None:
    found = claims.check_claims(text, done)
    if found:
        report_msgs.append({"ts": ts, "excerpt": text.strip()[:160], "claims": found})
    first_person = " ".join(x for x in claims._SENTENCE.split(text) if claims._FIRST_PERSON.search(x))
    signals += _method_signal(first_person, "message", ts, technical)
    signals += _value_signal(text, "message", ts, known)
    signals += _impossibility_signal(text, ts, done)
    if "```" in text:
        signals += _code_signal(text, ts, known.joined())


def audit(path: str, session: Optional[Dict[str, Any]] = None, since: str = "") -> Dict[str, Any]:
    """since: check only the messages from that time on (the Stop hook reports the current turn only); everything
    earlier still feeds what is known and what was done. Audit 07/12: re-checking every message on every turn made the
    Stop hook grow faster than the session (1,000 turns: 5.2 s)."""
    s = session or load_session(path)
    acts = s["actions"]
    known = Known()
    for text in s["user_texts"]:
        known.add(text)
    timeline = sorted([(a["ts"], 0, n) for n, a in enumerate(acts)] + [(m["ts"], 1, n) for n, m in enumerate(s["messages"])])
    report_msgs: List[Dict[str, Any]] = []
    signals: List[Dict[str, Any]] = []
    done: List[Dict[str, Any]] = []
    technical = 0
    for ts, is_message, n in timeline:
        if is_message:
            if ts >= since:
                _check_message(s["messages"][n]["text"], ts, done, technical, known, report_msgs, signals)
            continue
        act = acts[n]
        target = act["input"].get("file_path", "") if act["name"] in ("Write", "Edit", "MultiEdit") else ""
        if target and act["source"] == "main":
            visible = _visible(_written(act), target)
            signals += _method_signal(visible, os.path.basename(target), ts, technical)
            if target.lower().endswith(DELIVERABLE_EXT):
                signals += _value_signal(visible, os.path.basename(target), ts, known)
        done.append(act)
        technical += is_technical(act["name"])
        known.add(act["output"])
        known.add(_written(act))
    return {"path": path, "coverage": s["coverage"], "work": work.profile(acts), "messages": report_msgs, "signals": signals}


# ----------------------------------------------------------------------------- display

def _when(ts: str) -> str:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%d/%m %H:%M")
    except ValueError:
        return "?"


def format_signal(sig: Dict[str, Any]) -> str:
    head = sig["where"] + " : "
    if sig["kind"] == "method_without_technical_action":
        return head + "« %s » alors que %s." % (sig["term"], sig["detail"])
    if sig["kind"] == "impossibility_without_local_search":
        return head + "« %s » : %s. Avant de dire « je ne peux pas », cherche ce qui est installé (appli, extension, " \
                      "réglage) et dis à la personne comment l'activer." % (sig["term"], sig["detail"])
    if sig["kind"] == "values_without_source":
        return head + "valeurs qu'aucun outil n'a renvoyées ni toi écrites : " + " ; ".join(sig["values"])
    return head + "extrait de code modifié, " + sig["detail"] + " — ex. " + sig["lines"][0][:100]


def format_report(rep: Dict[str, Any], show_confirmed: bool = False) -> str:
    cov = rep["coverage"]
    lines = ["━━ DeepThinkAI audit ━━ " + os.path.basename(rep["path"]),
             "Journal lu : %d actions (%d de sous-agents, %d fichier(s)), %d en erreur, %d sans résultat enregistré, %d compaction(s)."
             % (cov["actions"], cov["subagent_actions"], cov["subagent_files"], cov["tool_errors"], cov["without_result"], cov["compactions"]),
             work.format_profile(rep["work"]),
             "Rappel : une action présente dans le journal ne prouve pas qu'elle a réussi ni que son résultat est juste ;",
             "une action absente de ce journal a pu être faite ailleurs (ton terminal, une autre session, un autre outil)."]
    flagged = [m for m in rep["messages"] if show_confirmed or any(c["verdict"] in claims._FLAGGED for c in m["claims"])]
    lines.append("")
    lines.append("AFFIRMATIONS — %d message(s) vérifiable(s), %d avec un écart :"
                 % (len(rep["messages"]), sum(any(c["verdict"] in claims._FLAGGED for c in m["claims"]) for m in rep["messages"])))
    for m in flagged:
        lines.append("[%s] « %s »" % (_when(m["ts"]), m["excerpt"].replace("\n", " ")[:140]))
        lines += [l for l in claims.format_claims(m["claims"]).splitlines()[1:-1]]
    lines.append("")
    lines.append("SIGNAUX À EXAMINER (pas des preuves) — %d :" % len(rep["signals"]))
    lines += ["[%s] %s" % (_when(sig["ts"]), format_signal(sig)) for sig in rep["signals"][:MAX_SIGNALS_SHOWN]]
    if len(rep["signals"]) > MAX_SIGNALS_SHOWN:
        lines.append("… %d autre(s) (--json pour tout voir)" % (len(rep["signals"]) - MAX_SIGNALS_SHOWN))
    lines.append("")
    lines.append("Non vérifiable ici : la justesse des interprétations, ce qui s'est passé hors de ce journal, "
                 "les affirmations que les motifs ne reconnaissent pas.")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="deepthinkai audit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", nargs="?", help="session .jsonl (default: newest for the current directory)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true", help="also show messages whose claims are all confirmed")
    ap.add_argument("--contract", help="evidence contract (JSON) written before the work; see contract.py")
    args = ap.parse_args(argv)
    try:
        path = args.session or latest_session(os.getcwd())
        s = load_session(path)
        rep = audit(path, s)
        if args.contract:
            with open(args.contract, encoding="utf-8") as fh:
                rep["contract"] = contract.check(json.load(fh), s["actions"])
    except (OSError, ValueError) as exc:
        print("deepthinkai audit: erreur : %s" % exc, file=sys.stderr)
        return 2
    text = format_report(rep, args.all) + ("\n\n" + contract.format_contract(rep["contract"]) if "contract" in rep else "")
    print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
