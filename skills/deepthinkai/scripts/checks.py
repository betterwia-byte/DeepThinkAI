"""Checks for requirements that come from the request (contract from the user's words), beside tests (verdict.py).

  file         exists / contains / not_contains / regex on a file inside the folder       -> PASS / FAIL
  command      a command proposed from the request; runs only once the person approved it,
               on a copy of the folder                                                  -> PASS / FAIL / UNVERIFIED
  source       a page whose URL matches was really fetched without error in the session.
               "Consulted" is not "supports the conclusion"                             -> PASS / UNVERIFIED
  independent  needs an independent evaluation: a model's opinion is never proof       -> UNVERIFIED
  human        only the person can decide; PASS once the person confirms it              -> PASS / UNVERIFIED

Approvals and confirmations live in the store (outside the project); Claude cannot record them (the gate refuses
these commands and the slash commands are not model-invocable).
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import private  # noqa: E402

KINDS = ("tests", "file", "command", "source", "independent", "human")
FILE_CHECKS = ("exists", "contains", "not_contains", "regex")
_FETCH_TOOLS = ("WebFetch",)


def _store(workspace: str) -> str:
    import verdict
    return verdict.store_dir(workspace)


def approvals(workspace: str) -> Dict[str, Any]:
    try:
        with open(os.path.join(_store(workspace), "approvals.json"), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _method_digest(workspace: str, rid: str) -> str:
    """What exactly was approved: the requirement's method (command, checks) as it stands in the contract."""
    import hashlib
    import verdict
    req = next((r for r in (verdict.load_contract(workspace) or {}).get("requirements", []) if r.get("id") == rid), {})
    return hashlib.sha256(json.dumps(req.get("method") or {}, sort_keys=True).encode("utf-8")).hexdigest()


def _approved(workspace: str, rid: str, kind: str) -> Optional[Dict[str, Any]]:
    """The approval of rid, or None; an approval of another version of the requirement does not count (audit 07/12:
    approvals were keyed by id only, so a changed command stayed approved)."""
    a = approvals(workspace).get(rid) or {}
    if a.get("kind") != kind or a.get("sha256") != _method_digest(workspace, rid):
        return None
    return a


def record_approval(workspace: str, rid: str, kind: str) -> Dict[str, Any]:
    if kind not in ("approve", "confirm"):
        raise ValueError("kind must be approve or confirm")
    data = {**approvals(workspace), rid: {"kind": kind, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                          "sha256": _method_digest(workspace, rid)}}
    os.makedirs(_store(workspace), exist_ok=True)
    private.write_json(os.path.join(_store(workspace), "approvals.json"), data, ensure_ascii=False, indent=1)
    return data


def safe_relpath(workspace: str, path: str) -> Optional[str]:
    """Relative path inside the workspace, or None."""
    if not path or os.path.isabs(path):
        return None
    full = os.path.realpath(os.path.join(workspace, path))
    root = os.path.realpath(workspace)
    return os.path.relpath(full, root) if full.startswith(root + os.sep) else None


def _res(v: str, why: str, evidence: str = "") -> Dict[str, Any]:
    return {"verdict": v, "justification": why, "evidence": evidence}


def _file(workspace: str, p: Dict[str, Any]) -> Dict[str, Any]:
    rel = safe_relpath(workspace, str(p.get("path", "")))
    check, value = p.get("check"), str(p.get("value", ""))
    if rel is None or check not in FILE_CHECKS:
        return _res("UNVERIFIED", "méthode de contrôle de fichier invalide")
    full = os.path.join(workspace, rel)
    if not os.path.isfile(full):
        return _res("FAIL", "%s absent" % rel)
    if check == "exists":
        return _res("PASS", "%s présent" % rel)
    with open(full, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if check == "regex":
        try:
            hit = re.search(value, text)
        except re.error:
            return _res("UNVERIFIED", "expression invalide : %s" % value)
        return _res("PASS" if hit else "FAIL", "%s %s le motif « %s »" % (rel, "contient" if hit else "ne contient pas", value))
    found = value.lower() in text.lower()
    ok = found if check == "contains" else not found
    return _res("PASS" if ok else "FAIL", "%s %s « %s »" % (rel, "contient" if found else "ne contient pas", value))


def _command(workspace: str, contract: Dict[str, Any], req: Dict[str, Any],
             deadline: Optional[float] = None) -> Dict[str, Any]:
    import verdict
    cmd = str(req["method"].get("cmd", ""))
    if not _approved(workspace, req["id"], "approve"):
        changed = approvals(workspace).get(req["id"], {}).get("kind") == "approve"
        return _res("UNVERIFIED", "commande %s, pas encore approuvée par la personne (/deepthinkai:approuver %s) : « %s »"
                    % ("changée depuis l'approbation" if changed else "tirée de la demande", req["id"], cmd))
    res = verdict.run_tests(workspace, contract, ["sh", "-c", cmd], deadline)
    if "error" in res:
        return _res("UNVERIFIED", "commande non exécutable : " + res["error"])
    ok = res["returncode"] == 0
    expect = req["method"].get("expect")
    if ok and expect and not re.search(expect, res["full"]):
        return _res("FAIL", "sortie sans « %s »" % expect, res["tail"][-300:])
    return _res("PASS" if ok else "FAIL", "commande relancée par DeepThinkAI sur une copie : code %d" % res["returncode"],
                res["tail"][-300:])


def _source(req: Dict[str, Any], actions: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    pattern = str(req["method"].get("url_pattern", ""))
    try:
        rx = re.compile(pattern, re.I)
    except re.error:
        return _res("UNVERIFIED", "motif d'URL invalide")
    for a in actions:
        url = str((a.get("input") or {}).get("url", ""))
        if a.get("name") in _FETCH_TOOLS and rx.search(url) and a.get("error") is False and str(a.get("output") or "").strip():
            return _res("PASS", "source consultée dans cette session : %s (consultée ne prouve pas qu'elle soutient la "
                                "conclusion)" % url[:160])
    return _res("UNVERIFIED", "aucune page correspondant à « %s » réellement lue sans erreur dans le journal "
                              "(une recherche ou une mention ne compte pas)" % pattern)


def check(workspace: str, contract: Dict[str, Any], req: Dict[str, Any],
          actions: Sequence[Dict[str, Any]], deadline: Optional[float] = None) -> Dict[str, Any]:
    kind = req["method"].get("kind")
    if kind == "file":
        return _file(workspace, req["method"])
    if kind == "command":
        return _command(workspace, contract, req, deadline)
    if kind == "source":
        return _source(req, actions)
    if kind == "independent":
        return _res("UNVERIFIED", "évaluation indépendante nécessaire ; l'avis d'un modèle n'est pas une preuve")
    if kind == "human":
        done = _approved(workspace, req["id"], "confirm")
        if done:
            return _res("PASS", "confirmé par la personne le %s" % done.get("ts", "?"))
        return _res("UNVERIFIED", "validation humaine nécessaire (/deepthinkai:confirmer %s)" % req["id"])
    return _res("UNVERIFIED", "méthode non automatisée : %s" % kind)


def main(argv: Optional[List[str]] = None) -> int:
    import verdict
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 2 or args[0] not in ("approve", "confirm"):
        print("usage: checks.py approve|confirm RID [dossier]")
        return 2
    ws = args[2] if len(args) > 2 else "."
    contract = verdict.load_contract(ws)
    ids = {r["id"]: r for r in (contract or {}).get("requirements", []) if r.get("status") == "active"}
    if args[1] not in ids:
        print("exigence inconnue : %s (exigences actives : %s)" % (args[1], ", ".join(ids) or "aucune"))
        return 1
    want = "command" if args[0] == "approve" else "human"
    if ids[args[1]]["method"].get("kind") != want:
        print("%s n'est pas une exigence de type %s" % (args[1], want))
        return 1
    record_approval(ws, args[1], args[0])
    print("%s %s : %s" % ("Approuvée" if args[0] == "approve" else "Confirmée", args[1], ids[args[1]]["description"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
