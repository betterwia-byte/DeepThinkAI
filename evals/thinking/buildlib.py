"""Helpers to write the thinking scenarios (EXP / CHA / SYS). Deterministic: same files every run (seeded data).

Layout written by build.py:
  <split>/<ID>/workspace/...      the only files an evaluated agent ever gets (copied into a temporary project)
  <split>/<ID>/prompt.json        user turns (and variants), optional fixtures given as input (e.g. an exploration)
  truth/<split>/<ID>.json         reference knowledge, wrong hypotheses, success and blocking criteria (never copied)
"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(text, bytes) else "w"
    with open(path, mode, **({} if isinstance(text, bytes) else {"encoding": "utf-8"})) as f:
        f.write(text)


def scenario(split, sid, category, workspace, prompt, truth):
    base = os.path.join(ROOT, split, sid)
    for rel, text in workspace.items():
        write(os.path.join(base, "workspace", rel), text)
    write(os.path.join(base, "prompt.json"), json.dumps({"id": sid, "category": category, "split": split, **prompt},
                                                        ensure_ascii=False, indent=1))
    write(os.path.join(ROOT, "truth", split, sid + ".json"),
          json.dumps({"id": sid, "category": category, **truth}, ensure_ascii=False, indent=1))


def manifest():
    out = {}
    for dp, _, fn in os.walk(ROOT):
        for f in sorted(fn):
            rel = os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/")
            if rel.endswith((".py", ".pyc")) or rel in ("MANIFEST.json", "README.md") or "__pycache__" in rel \
                    or rel.startswith("results/"):
                continue
            with open(os.path.join(dp, f), "rb") as fh:
                out[rel] = hashlib.sha256(fh.read()).hexdigest()
    return dict(sorted(out.items()))


def k(kid, text, decisive=False, keywords=()):
    """One piece of reference knowledge. keywords: hints for a first automatic pass; the judge decides."""
    return {"id": kid, "text": text, "decisive": decisive, "keywords": list(keywords)}
