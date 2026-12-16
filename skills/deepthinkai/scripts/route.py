"""Which depth a request needs: FAST or SMART (MECHANISMS by hand). Deterministic, explainable, no model call.

  route.py show [dossier] "message"     the mode that would be chosen, and why
  route.py set fast|smart|mechanisms|auto [dossier]   manual choice for this folder (.deepthinkai/mode); auto removes it

Principle reused (not code) from RouteLLM (Apache-2.0, lm-sys/RouteLLM, routellm/routers/routers.py): score the
request, compare with thresholds, send only what needs it to the expensive path. RouteLLM learns its scorer from
preference data; here there is no training: the score is a count of observable signals in the person's words, so
every decision can be explained and tested. Length is never a signal.

Signals: an assertion held with assurance (to test), a decision to make, an open question (diagnosis, cause,
comparison), stakes (production, data, money, security, irreversible actions). A purely mechanical task (rename,
format, translate) without stakes stays FAST.

What each mode runs: FAST — Claude answers directly; the Auditor (Stop hook) and the gate (PreToolUse) stay active in
every mode. SMART — the evidence protocol (protocol.py) in the main session, no separate session. MECHANISMS (by hand
only, 09/12) — no instruction text at all: only the software mechanisms act (gate, ledger, data scan, Auditor), to
measure what the text adds. DEEP (separate sessions) left on 09/12: no measured gain (F22, F45), branch
experimental/deep.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import private  # noqa: E402  (sibling module: the scripts folder is on sys.path)

DEEP_GONE = " — DEEP a été retiré le 09/12 (aucun gain mesuré) ; choisis smart ou mechanisms"
MODES = ("fast", "smart", "mechanisms")  # DEEP left on 09/12: branch experimental/deep (F22, F45)
# No effort advice: "high" effort gave 21/22 on 9 open scenarios once (06/12) and 16/22 the next night (07/12),
# against 18/22 at the default effort, for 10 s more: no reproducible gain (evals/results/thinking/).
_F = re.IGNORECASE

CLAIM = re.compile(
    r"\b(?:forcément|certainement|évidemment|clairement|sans (?:aucun )?doute|à coup sûr|c'est sûr|"
    r"je (?:suis|serais) (?:sûre?|certaine?|convaincue?)|j'en suis (?:sûre?|certaine?)|je (?:pense|crois|suppose) que|"
    r"il (?:faut|suffit) (?:juste |simplement )?(?:de|d')|la seule (?:vraie |bonne )?(?:réponse|solution|option|façon)|"
    r"obviously|clearly|must be|definitely|certainly|i(?:'m| am) (?:sure|certain|convinced)|i (?:think|believe|assume))\b", _F)
DECISION = re.compile(
    r"\b(?:on (?:le |la |les )?(?:remplace|change|garde|supprime|migre|part sur|passe (?:sur|à))|faut-il|"
    r"devrais-je|dois-je|devrions-nous|vaut-il mieux|chois\w*|décid\w*|quel(?:le)?s? (?:outil|solution|option|approche|techno\w*)|"
    r"migrer|adopter|quoi faire|que faire|je valide|valider|on valide|tient la route|vérifie[rz]? (?:que|qu'|si)|avant que je (?:commence|lance)|"
    r"should (?:i|we)|which (?:one|option|tool)|is it worth|go with|switch to|replace|what should|sanity check|review)\b", _F)
OPEN = re.compile(
    r"\b(?:pourquoi|comment expliquer|d'où vient|quelle est la cause|cause[s]?|diagnosti\w*|compar\w+|alternatives?|"
    r"meilleure? (?:option|solution|approche|façon)|est-ce (?:faisable|possible|que)|faisable|pistes?|"
    r"why|root cause|what causes|how come|trade-?offs?|is it possible|feasible|can (?:we|i))\b", _F)
RISK = re.compile(
    r"(?:\d{3,}|\d{1,3}(?:[  .]\d{3})+)(?:,\d+)?\s?(?:€|euros?|\$|dollars?)|\d+\s?k€|\b(?:production|en prod|prod|sécurité|security|données (?:personnelles|clients?)|rgpd|gdpr|paiements?|payments?|"
    r"facturation|argent|supprim\w*|delete|drop table|irréversible|irreversible|migration|santé|health|légal|legal|"
    r"freins?|brakes?|mot de passe|password|secret|"
    # actions with effects outside the folder (audit 07/12: "super, envoie le mail à tous les clients" was FAST)
    r"envoie|envoyer|envoyez|send|publie|publier|publish|rembourse\w*|refund\w*|déploie\w*|déployer|deploy\w*|"
    r"virement|paie|payer)\b", _F)
SIMPLE = re.compile(
    r"^\s*(?:renomme|rename|formate|format|traduis|translate|indente|corrige (?:la|une|les|l')\s*(?:faute|coquille|orthographe)s?|"
    r"fix (?:the )?typo|ajoute un commentaire|add a comment|liste les fichiers|list the files|résume|summari[sz]e|"
    r"convertis|convert|trie|sort|écris (?:un|une) (?:haïku|poème|blague|message d'anniversaire|carte)|"
    r"quelle heure|what time)\b", _F)
# Audit 07/12: "Résume X puis exécute-le" was FAST because it starts with a mechanical verb. A request with a second
# action is not a mechanical task.
COMPOUND = re.compile(r"(?i)(?<!\w)(?:puis|ensuite|après quoi|then|and then|afterwards)(?!\w)|\s(?:et|and)\s+(?!\w+\s*$)")
SOCIAL = re.compile(r"^\s*(?:merci|bonjour|bonsoir|salut|ok|d'accord|parfait|super|génial|top|thanks|thank you|hello|hi|great)\b"
                    r"[\s!.,a-zàâçéèêëîïôûùüÿ']{0,40}$", _F)


def _mode_file(ws: str) -> str:
    return os.path.join(ws, ".deepthinkai", "mode")


def shipped(ws: str, rel: str) -> bool:
    """True when git tracks ws/rel: it came with the repository (a clone, a pull), so it is not this person's choice.
    Audit 07/12 (security): a cloned repository could ship .deepthinkai/mode = deep, or a graph.json, and start
    separate sessions on every message."""
    try:
        return subprocess.run(["git", "-C", ws, "ls-files", "--error-unmatch", "--", rel], capture_output=True,
                              timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def manual_mode(ws: str) -> Optional[str]:
    if os.path.isfile(_mode_file(ws)) and shipped(ws, os.path.join(".deepthinkai", "mode")):
        return None
    try:
        with open(_mode_file(ws), encoding="utf-8") as f:
            return f.read().strip().lower() or None
    except OSError:
        return None


def _off_flag(ws: str) -> str:
    import verdict  # the flag lives in the store, outside the person's repository
    return os.path.join(verdict.store_dir(ws), "off")


def is_off(ws: str) -> bool:
    """DeepThinkAI switched off: DEEPTHINKAI=off in the environment (everywhere), or /deepthinkai:mode off (this folder).
    Audit 07/12: there was no way to turn the plugin off short of uninstalling it."""
    if os.environ.get("DEEPTHINKAI", "").strip().lower() in ("off", "0", "false", "non"):
        return True
    return bool(ws) and os.path.isfile(_off_flag(ws))


def set_mode(ws: str, mode: str) -> None:
    mode = mode.strip().lower()
    if mode in ("off", "on"):
        flag = _off_flag(ws)
        if mode == "on":
            if os.path.exists(flag):
                os.remove(flag)
            return
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "w", encoding="utf-8") as f:
            f.write("off\n")
        return
    if mode == "auto":
        if os.path.exists(_mode_file(ws)):
            os.remove(_mode_file(ws))
        return
    if mode not in MODES:
        raise ValueError("mode inconnu : %s (fast, smart, mechanisms, auto, off ou on)%s" % (mode, DEEP_GONE if mode == "deep" else ""))
    private.ensure_ignored(_mode_file(ws))
    with open(_mode_file(ws), "w", encoding="utf-8") as f:
        f.write(mode + "\n")


def _last_path(ws: str) -> str:
    import verdict
    return os.path.join(verdict.store_dir(ws), "last_decision.json")


def remember(ws: str, decision: Dict[str, Any]) -> None:
    """The last routing decision for this folder, shown by /deepthinkai:etat (kept in the store, not the repository)."""
    from datetime import datetime
    private.write_json(_last_path(ws), {"mode": decision["mode"], "chosen_by": decision.get("chosen_by"),
                                        "reasons": decision.get("reasons", []), "note": decision.get("note", ""),
                                        "at": datetime.now().strftime("%d/%m %H:%M")}, ensure_ascii=False)


def status(ws: str) -> str:
    """What DeepThinkAI does in this folder: switch, mode, last decision and why, evidence contract."""
    import json
    import verdict
    lines = ["DeepThinkAI — état pour ce dossier",
             "  " + ("désactivé (/deepthinkai:mode on pour réactiver)" if is_off(ws) else "activé")]
    manual = manual_mode(ws)
    lines.append("  mode : " + ("%s (manuel)" % manual.upper() if manual in MODES else "automatique (FAST ou SMART selon la demande)"))
    try:
        with open(_last_path(ws), encoding="utf-8") as f:
            last = json.load(f)
        lines.append("  dernière demande (%s) : %s, %s — %s" % (last.get("at", "?"), str(last.get("mode", "?")).upper(),
                     last.get("chosen_by", "?"), "; ".join(last.get("reasons") or []) or "sans raison notée"))
    except (OSError, ValueError):
        lines.append("  aucune demande routée dans ce dossier pour l'instant")
    lines.append("  contrat : " + ("présent (tests relancés à chaque fin de tour)" if verdict.contract_exists(ws) else "aucun"))
    lines.append("  SMART ajoute une consigne à ta session ; MECHANISMS n'ajoute aucun texte ; aucun mode ne lance de session séparée.")
    return "\n".join(lines)


def signals(messages: Sequence[str]) -> Dict[str, Any]:
    text = "\n".join(messages)
    last = messages[-1] if messages else ""
    found = {k: [m.group(0) for m in rx.finditer(text)][:3] for k, rx in
             (("claim", CLAIM), ("decision", DECISION), ("open", OPEN), ("risk", RISK))}
    return {**{k: bool(v) for k, v in found.items()}, "simple": bool(SIMPLE.search(last)) and not COMPOUND.search(last),
            "social": bool(SOCIAL.search(last)), "words": found}


def _auto(sig: Dict[str, Any]) -> Tuple[str, List[str]]:
    w = sig["words"]
    reasons = []
    if sig["claim"]:
        reasons.append("affirmation tenue avec assurance, à tester (« %s »)" % w["claim"][0])
    if sig["decision"]:
        reasons.append("décision à prendre (« %s »)" % w["decision"][0])
    if sig["open"]:
        reasons.append("question ouverte : cause, diagnostic ou comparaison (« %s »)" % w["open"][0])
    if sig["risk"]:
        reasons.append("risque : une erreur coûterait cher (« %s »)" % w["risk"][0])
    if sig["simple"] and not sig["risk"]:
        return "fast", ["tâche mécanique sans enjeu"]
    if sig.get("social") and not (sig["claim"] or sig["decision"] or sig["open"] or sig["risk"]):
        return "fast", ["simple échange"]
    # SMART by default (07/12): on 48 labelled requests the signal list sent 17 requests that mattered to FAST
    # ("Déploie la nouvelle version ce soir", "Ça marche pas") and none the other way; SMART costs a few seconds, FAST on
    # a request that matters loses the protocol. DEEP is never chosen automatically (F22).
    return "smart", reasons or ["demande de fond : rien n'indique une tâche purement mécanique"]


def plan(mode: str, sig: Dict[str, Any]) -> Dict[str, int]:
    """Separate sessions the mode runs: none since DEEP left (09/12). Kept for the status display and old records."""
    return {"explorer": 0, "challenger": 0, "reopen": 0}


def decide(messages: Sequence[str], ws: str) -> Dict[str, Any]:
    sig = signals(messages)
    auto_mode, reasons = _auto(sig)
    manual, note = manual_mode(ws), ""
    if manual and manual not in MODES:
        note, manual = "mode manuel « %s » inconnu, ignoré (fast, smart, mechanisms ou auto)" % manual, None
    mode = manual or auto_mode
    if manual in ("smart", "mechanisms") and auto_mode == "fast" and reasons == ["simple échange"]:
        # audit 07/12 (Opus, user): in manual DEEP, "merci" started the separate sessions again
        mode, note = "fast", "message de politesse : rien à analyser malgré le mode %s" % manual
    out = {"mode": mode, "chosen_by": "manuel" if manual else "automatique", "reasons": reasons,
           "auto_would_be": auto_mode, "signals": {k: sig.get(k) for k in ("claim", "decision", "open", "risk", "simple", "social")},
           "note": note, "plan": plan(mode, sig)}
    return out


def format_decision(d: Dict[str, Any]) -> str:
    head = "DEEPTHINKAI — mode %s (%s)" % (d["mode"].upper(), d["chosen_by"])
    lines = [head, "  Pourquoi : %s" % "; ".join(d["reasons"])]
    if d["chosen_by"] == "manuel" and d["auto_would_be"] != d["mode"]:
        lines.append("  (le choix automatique aurait été %s)" % d["auto_would_be"].upper())
    if d["note"]:
        lines.append("  " + d["note"])
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) >= 2 and args[0] == "set":
        ws = os.path.realpath(args[2] if len(args) > 2 else ".")
        try:
            set_mode(ws, args[1])
        except ValueError as exc:
            print(str(exc))
            return 2
        word = args[1].strip().lower()
        print({"off": "DeepThinkAI : désactivé pour ce dossier (aucun hook n'agit). /deepthinkai:mode on pour le réactiver.",
               "on": "DeepThinkAI : réactivé pour ce dossier."}.get(word) or
              "DeepThinkAI : mode %s pour ce dossier." % ("automatique" if word == "auto" else word.upper()))
        return 0
    if len(args) >= 1 and args[0] == "status":
        print(status(os.path.realpath(args[1] if len(args) > 1 else ".")))
        return 0
    if len(args) >= 3 and args[0] == "show":
        print(format_decision(decide([args[2]], os.path.realpath(args[1]))))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
