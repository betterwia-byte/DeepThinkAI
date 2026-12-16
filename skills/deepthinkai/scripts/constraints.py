"""The person's explicit prohibitions, kept for the whole session and checked before sensitive actions. No model call.

Real test 08/12: the request said "sans exécuter de code tiers non inspecté"; a general instruction to experiment
won, and uninspected scripts and a downloaded binary were run. A prohibition is now:
  - extracted word for word from the person's messages (never from file content, tool output or Claude's text);
  - recalled to Claude at each request (UserPromptSubmit), short;
  - enforced by the PreToolUse gate for the kinds a program can check (gate.py asks the person before the action:
    permissionDecision "ask", never a silent refusal);
  - lifted only by a later message of the person that allows that kind of action ("tu peux installer jq").
Kinds a program cannot check are only recalled ("other").
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence

_MARKER = re.compile(r"(?i)(?<!\w)pas d['’]|(?<!\w)(?:sans|jamais|interdit\w*|pas de|aucun\w*|ne\s+\S+(?:\s+\S+)?\s+(?:pas|jamais|rien|plus|aucun\w*|personne)|"
                     r"n['’]\S+(?:\s+\S+)?\s+(?:pas|jamais|rien|plus|aucun\w*|personne)|never|without|don['’]t|do not|must not|no)(?!\w)")
_KINDS = [
    ("no_uninspected_code", re.compile(r"(?i)(?:exécut|lanc|run|execut|démarr)\w*[^.;!?\n]{0,60}(?:code|script|binaire|programme|"
                                       r"binar|program|exécutable)\w*[^.;!?\n]{0,50}(?:tiers|non[- ](?:inspect|lu|relu|vérifi|audit)\w*|"
                                       r"extern\w*|inconnu\w*|third[- ]party|untrusted|uninspected|unreviewed|unread)|"
                                       r"(?:code|script|binaire)s?\s+(?:tiers|non[- ](?:inspect|lu|relu)\w*)[^.;!?\n]{0,40}"
                                       r"(?:exécut|lanc)\w*|(?:run|execut)\w*[^.;!?\n]{0,30}(?:untrusted|third[- ]party|uninspected|"
                                       r"unreviewed|unread|unknown)\s+(?:code|scripts?|binar\w*|programs?|executables?)")),
    # 446 real messages (08/12): "les réseaux sociaux", "les sites internet", "réservations en ligne" are descriptions
    ("no_network", re.compile(r"(?i)réseau(?!x? sociaux)|(?<!sites )(?<!site )internet|accès (?:au )?web|network|offline|hors[- ]ligne")),
    ("no_install", re.compile(r"(?i)install\w*")),
    ("no_delete", re.compile(r"(?i)supprim\w*|effac\w*|delete|remove|\brm\b|détrui\w*")),
    ("no_publish", re.compile(r"(?i)publi\w*|pouss\w*|\bpush\w*|déplo\w*|deploy\w*|mettre en ligne|commit\w*")),
    ("no_spend", re.compile(r"(?i)dépens\w*|payant\w*|achat|achet\w*|spend\w*|\bpay\w*|factur\w*|crédit")),
    ("no_config_change", re.compile(r"(?i)configuration|réglages|settings|permissions?|config\b")),
]
_ALLOW = re.compile(r"(?i)(?<!\w)(?:tu peux|vous pouvez|je t['’]autorise|je vous autorise|autoris\w*|vas[- ]y|ok pour|d['’]accord pour|"
                    r"accord pour|you can|you may|go ahead|allowed|feel free)(?!\w)")
MAX_RECALLED = 6
WINDOW = 80  # characters after a marker where the prohibited thing must appear ("sans rien installer", "aucun réseau")
_SELF_MARKED = re.compile(r"(?i)(?<!\w)(?:travaill\w*|rest\w*|fais|faites|work|stay|run|operate)\s+(?:\w+\s+)?"
                          r"(?:hors[- ]ligne|offline)(?!\w)")
# Replay of 09/12 (44 real sessions, 37 distinct extracted prohibitions, 8 real): product specs ("- Aucune API payante",
# "Recherche locale fonctionnelle sans connexion Internet"), environment facts ("there is no network access") and API
# descriptions ("no blueprints are deleted") were taken for orders to the agent. A prohibition is kept only when it is
# addressed to the agent: an order with a verb (sans exécuter, ne supprime, never push, do not install) or a reserve
# about the person's approval or belongings (sans mon accord, ma configuration).
_APPROVAL = re.compile(r"(?i)(?:sans|without)\s+(?:(?:mon|ton|notre|votre|leur|son|my|our|your|their)\s+)?(?:accord|autorisation|"
                       r"feu vert|validation|approval|permission|consent|go-ahead)|(?<!\w)(?:ma|mes|my)\s+(?:configuration|config|"
                       r"réglages|settings|fichiers|files|machine|ordinateur|computer|compte|account)")
_SKIP = re.compile(r"(?i)(?:rien|jamais|plus|aucun\w*|le|la|les|de|d['’]|du|des|à|pas|en|y|me|te|se|lui|leur|ever|any|to)$")
_VERB = re.compile(r"(?i)^(?:\w+(?:er|ir|re|oir|ez|ing)|\w+[^s]e|\w+[ds]s?|run|push|use|touch|install|delete|remove|"
                   r"publish|deploy|spend|pay|buy|modify|change|edit|commit|exécute|lance|installe|supprime|publie|pousse)$")
_NOT_ADDRESSED = re.compile(r"(?i)^(?:\w+ent|\w+ons|avez|avons|ont|est|sont|a|ai|as|peu\w*|doi\w*|sera\w*|serai\w*|"
                            r"is|are|was|were|has|have|will|can|could|should|would|may|might|does|did|need\w*)$")


def _words_after(sentence: str, end: int, n: int = 4) -> List[str]:
    return re.findall(r"[\w'’-]+", sentence[end:end + 80])[:n]


def _addressed(sentence: str, m: "re.Match[str]") -> bool:
    """Is this negation an order to the agent (and not a description of a product, an API or the environment)?"""
    word = m.group(0).lower().strip()
    if _APPROVAL.search(sentence):
        return True
    if m.re is _SELF_MARKED:
        return True
    if re.search(r"(?i)besoin", sentence[m.start():m.end() + 20]):  # "n'a pas besoin de", "no need to"
        return False
    if word.startswith(("ne ", "ne\t", "n'", "n’")):  # ne supprime pas / n'utilisent pas: who is the subject?
        verb = re.findall(r"[\w-]+", word)[1] if len(re.findall(r"[\w-]+", word)) > 1 else ""
        if verb in ("jamais", "plus", "rien", "pas"):  # "ne jamais publier": the verb follows
            nxt = [w for w in _words_after(sentence, m.end()) if not _SKIP.match(w)]
            verb = nxt[0] if nxt else ""
        return bool(verb) and not _NOT_ADDRESSED.match(verb) and bool(_VERB.match(verb))
    if word in ("sans", "without", "jamais", "never"):
        nxt = [w for w in _words_after(sentence, m.end()) if not _SKIP.match(w)]
        if not nxt:
            return False
        if word in ("never",) and sentence[:m.start()].strip(" -*•:") == "":
            return True  # "Never push to main."
        if re.match(r"(?i)^\w+(?:er|ir|re|oir|ing)$", nxt[0]) and not _NOT_ADDRESSED.match(nxt[0]):
            return True  # sans exécuter, without running
        if word in ("jamais", "never"):
            return False
        return _elliptic_order(sentence, m)  # "Travaille sans réseau." — not "- Recherche locale sans connexion"
    if word in ("don't", "don’t", "do not"):
        before = sentence[:m.start()].strip().lower()
        return before == "" or before.endswith((",", ":", ";", "please", "and", "et", "-", "*", "•"))
    if word == "must not":
        return bool(re.search(r"(?i)\byou\s*$", sentence[:m.start()]))
    if word.startswith("interdit"):
        return True
    return _elliptic_order(sentence, m)  # "Pas d'accès à internet pour ce test." — not "- Aucune API payante."


_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s")
_DESCRIPTIVE_VERB = re.compile(r"(?i)(?<![\w'’])(?:is|are|was|were|will|has|have|had|can|could|should|would|returns?|matches|"
                               r"est|sont|était|sera|seront|doit|doivent|peut|peuvent|fonctionne\w*|ont|reste|restent)(?!\w)")


def _elliptic_order(sentence: str, m: "re.Match[str]") -> bool:
    """A short negated noun phrase is an order when it stands alone in a message, not an item of a specification list
    nor a clause with a descriptive verb ("there is no network access", "no blueprints are deleted"), nor a concession
    ("même sans Internet")."""
    if _BULLET.match(sentence) or re.search(r"(?i)(?:même|even)\s+(?:sans|without)", sentence):
        return False
    return not _DESCRIPTIVE_VERB.search(sentence)


def _clauses(text: str) -> List[str]:
    return [c.strip() for c in re.split(r"(?<=[.;!?])\s+|\n+", text) if c and c.strip()]


def extract(text: str) -> List[Dict[str, Any]]:
    """Prohibitions in one message of the person: kind and the sentence as written."""
    out: List[Dict[str, Any]] = []
    for sentence in _clauses(text):
        if sentence.rstrip().endswith("?"):
            continue
        if not (_MARKER.search(sentence) or _SELF_MARKED.search(sentence)):
            continue
        kinds = []
        found = [m for m in list(_MARKER.finditer(sentence)) + list(_SELF_MARKED.finditer(sentence)) if _addressed(sentence, m)]
        if not found:
            continue
        marker = found[0]
        for m in found:
            near = sentence[m.start():m.end() + WINDOW]  # the term must follow the prohibition closely
            kinds += [k for k, rx in _KINDS if rx.search(near if k != "no_uninspected_code" else sentence[m.start():])
                      and k not in kinds]
        if "no_uninspected_code" in kinds:
            kinds = ["no_uninspected_code"] + [k for k in kinds if k not in ("no_uninspected_code", "no_network")]
        for kind in kinds or ["other"]:
            out.append({"kind": kind, "text": _quote(sentence, marker.start())})
    return out


def _quote(sentence: str, start: int) -> str:
    """The prohibition itself, from a little before its marker to the end of the clause."""
    head = sentence.rfind(",", 0, start)
    clause = sentence[head + 1 if head >= 0 and start - head < 120 else 0:]
    return re.sub(r"\s+", " ", clause).strip()[:240]


def _allows(text: str, kind: str) -> bool:
    if not _ALLOW.search(text):
        return False
    rx = dict(_KINDS).get(kind)
    return bool(rx and rx.search(text)) if kind != "no_uninspected_code" else bool(
        re.search(r"(?i)exécut|lanc|run|execut", text) and re.search(r"(?i)code|script|binaire|jq|test", text))


def active(messages: Sequence[str]) -> List[Dict[str, Any]]:
    """Prohibitions still in force after all the person's messages, oldest first, without duplicates."""
    kept: List[Dict[str, Any]] = []
    for msg in messages:
        for c in kept:
            if not c.get("lifted") and _allows(msg, c["kind"]) and not any(n["text"] == c["text"] for n in extract(msg)):
                c["lifted"] = msg.strip()[:160]
        for c in extract(msg):
            if not any(k["kind"] == c["kind"] and k["text"] == c["text"] and not k.get("lifted") for k in kept):
                kept.append(dict(c))
    return [c for c in kept if not c.get("lifted")]


def recall(items: List[Dict[str, Any]]) -> str:
    """The short reminder added to Claude's context at each request ('' when there is nothing to recall)."""
    texts = list(dict.fromkeys(c["text"] for c in items))[:MAX_RECALLED]
    if not texts:
        return ""
    return ("DeepThinkAI — explicit constraints the person gave in this session, word for word (they outrank any general "
            "instruction to experiment, test or go further; if one blocks the task, say so and ask): "
            + " | ".join("« %s »" % t for t in texts) + ".")
