"""Structure, logic and time in data files (JSON, JSONL, CSV), beyond the distribution checks of datascan.py.
No model call. Each check reports a count a person can verify, with an example.

  - field missing from a few records of a collection where nearly all have it, or of a mixed type;
  - identifiers (id, uuid, slug, key) that repeat; identical records;
  - the same records in a training file and a test/validation file next to it (leakage);
  - dates in the future, or a start after its end (start/end, created/updated, min/max, from/to).

Method from data-validation tools (Great Expectations, Deequ, TFDV: completeness, uniqueness, type consistency,
train/serving skew), reduced to checks with a threshold so that a normal file says nothing.
"""
from __future__ import annotations

import csv
import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import datascan

MIN_RECORDS = 20
PRESENT_SHARE = 0.9  # a field nearly all records have
MAX_FINDINGS = 8
_ID_FIELD = re.compile(r"^(?:[Ii][Dd]|uuid|UUID|guid|GUID|slug|key|_id|\w+_id|\w+_uuid|[a-z]\w*Id|[a-z]\w*ID)$")
_TIME_FIELD = re.compile(r"(?i)(?:date|time|_at$|^at$|created|updated|modified|timestamp|^ts$|deadline|expires?)")
_PAIRS = [("start", "end"), ("begin", "end"), ("created", "updated"), ("created", "modified"), ("min", "max"),
          ("from", "to"), ("debut", "fin"), ("start_date", "end_date"), ("opened", "closed"), ("low", "high")]
_SPLIT = re.compile(r"(?i)(?:^|[_.-])(train|training|fit|fitting|learn|test|testing|val|valid|validation|dev|eval|"
                    r"held|heldout|holdout|held-out)(?:[_.-]|$)")


def _parse_time(v: Any) -> Optional[datetime]:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if 1e9 <= v <= 4e9:
            return datetime.fromtimestamp(v, tz=timezone.utc)
        if 1e12 <= v <= 4e12:
            return datetime.fromtimestamp(v / 1000, tz=timezone.utc)
        return None
    if not isinstance(v, str) or not re.match(r"^\d{4}-\d{2}-\d{2}", v):
        return None
    try:
        d = datetime.fromisoformat(v.replace("Z", "+00:00")[:32])
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _number(v: Any) -> Optional[float]:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", v.strip()):
        return float(v)
    return None


def _type(v: Any) -> str:
    if v is None or v == "":
        return "vide"
    if isinstance(v, bool):
        return "booléen"
    if isinstance(v, (int, float)):
        return "nombre"
    if isinstance(v, str):
        return "nombre-texte" if re.fullmatch(r"-?\d+(?:\.\d+)?", v.strip()) else "texte"
    return "liste" if isinstance(v, list) else "objet"


def _top_records(path: str) -> List[Dict[str, Any]]:
    """The records of a file's main collection: CSV rows, JSONL lines, a top-level list, or the longest list one level
    down. Not every object nested anywhere (09/12: sub-items repeated inside each case looked like duplicates)."""
    if path.lower().endswith((".csv", ".jsonl")):
        return datascan._load(path)
    with open(path, encoding="utf-8", errors="replace") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list)]
        data = max(lists, key=len) if lists else []
    return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []


def _collections(records: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
    """Records of one file's main collection, grouped by their first key (a JSON file can hold several kinds). Not by
    their first three keys: a record missing its third field fell into a group of its own (Codex benchmark 09/12)."""
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[next(iter(r), "")].append(r)
    big = [g for g in groups.values() if len(g) >= MIN_RECORDS]
    return big or ([records] if len(records) >= MIN_RECORDS else [])


def _completeness(rel: str, recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    n = len(recs)
    keys = Counter(k for r in recs for k in r)
    for k, c in keys.items():
        if PRESENT_SHARE <= c / n < 1 and n - c <= max(3, n // 20):
            ex = next(i for i, r in enumerate(recs) if k not in r)
            out.append({"kind": "missing_field", "file": rel, "field": k, "count": n - c, "total": n, "example": ex})
        types = Counter(_type(r[k]) for r in recs if k in r and r[k] not in (None, ""))
        if len(types) >= 2 and sum(types.values()) >= MIN_RECORDS:
            (major, mc), (minor, nc) = types.most_common(2)
            if major in ("nombre", "nombre-texte") and minor == "texte" and mc / sum(types.values()) >= 0.9 \
                    and nc <= max(3, n // 20):
                ex = next(i for i, r in enumerate(recs) if k in r and _type(r[k]) == minor)
                out.append({"kind": "mixed_type", "file": rel, "field": k, "major": major, "minor": minor, "count": nc,
                            "total": sum(types.values()), "example": ex})
    return out


_ID_VALUE = re.compile(r"^(?:[A-Za-z]{1,8}[-_]?\d{2,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")


def _id_like(recs: List[Dict[str, Any]]) -> set:
    """Fields whose values look like identifiers (MUR-0101, a uuid) and are nearly all distinct, whatever their name
    (Codex benchmark 2, 09/12: "work_ref", "tile_key")."""
    out = set()
    for k in {k for r in recs[:50] for k in r}:
        vals = [r[k] for r in recs if isinstance(r.get(k), str)]
        if len(vals) >= MIN_RECORDS and sum(1 for v in vals if _ID_VALUE.match(v)) >= 0.95 * len(vals) \
                and len(set(vals)) >= 0.9 * len(vals):
            out.add(k)
    return out


def _uniqueness(rel: str, recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for k in {k for r in recs for k in r if _ID_FIELD.match(k)} | _id_like(recs):
        vals = [json.dumps(r[k], ensure_ascii=False) for r in recs if k in r and r[k] not in (None, "")]
        if len(vals) < MIN_RECORDS or len(set(vals)) < 0.5 * len(vals):  # mostly repeated: a foreign key, not an id
            continue
        dup = [v for v, c in Counter(vals).items() if c > 1]
        if dup and len(dup) <= max(3, len(set(vals)) // 20):
            out.append({"kind": "duplicate_id", "file": rel, "field": k, "count": len(dup), "total": len(vals),
                        "value": dup[0]})
    rows = Counter(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in recs if len(r) >= 3)
    dups = sum(c - 1 for c in rows.values() if c > 1)
    if dups and len(recs) >= MIN_RECORDS and dups <= max(3, len(recs) // 20):
        out.append({"kind": "duplicate_record", "file": rel, "count": dups, "total": len(recs)})
    return out


def _time_like(recs: List[Dict[str, Any]]) -> set:
    """Fields whose values are dates, whatever their name (Codex set 3, 09/12: shelved_on, released_day)."""
    out = set()
    for k in {k for r in recs[:50] for k in r}:
        vals = [r.get(k) for r in recs[:200] if r.get(k) not in (None, "")]
        if len(vals) >= MIN_RECORDS and sum(1 for v in vals if isinstance(v, str) and _parse_time(v)) >= 0.9 * len(vals):
            out.add(k)
    return out


def _time(rel: str, recs: List[Dict[str, Any]], now: datetime) -> List[Dict[str, Any]]:
    out = []
    fields = {k for r in recs[:200] for k in r if _TIME_FIELD.search(k)} | _time_like(recs)
    for k in fields:
        times = [(i, _parse_time(r.get(k))) for i, r in enumerate(recs)]
        times = [(i, t) for i, t in times if t]
        if len(times) < 3:
            continue
        future = [(i, t) for i, t in times if t > now + timedelta(days=2)]
        if future and not re.search(r"(?i)deadline|expir|due|until|end|scheduled|planned|next", k) and len(future) < len(times):
            out.append({"kind": "future_date", "file": rel, "field": k, "count": len(future), "total": len(times),
                        "value": future[0][1].date().isoformat(), "example": future[0][0]})
    out += _learned_order(rel, recs, fields)
    keys = {k.lower(): k for r in recs[:200] for k in r}
    for a, b in _PAIRS + [("started", "ended"), ("opened", "closed"), ("began", "ended"), ("starts", "ends")]:
        for ka in [k for lk, k in keys.items() if lk == a or lk.startswith(a + "_") or lk.endswith("_" + a)]:
            kb = keys.get(ka.lower().replace(a, b, 1))
            if not kb:
                continue
            bad, n = [], 0
            for i, r in enumerate(recs):
                va, vb = r.get(ka), r.get(kb)
                x, y = (_parse_time(va), _parse_time(vb))
                if (x is None or y is None) and (a, b) in (("min", "max"), ("low", "high")):
                    x, y = _number(va), _number(vb)
                if x is None or y is None:
                    continue
                n += 1
                if x > y:
                    bad.append(i)
            if bad and n >= 3 and len(bad) <= n // 2:  # a majority would mean the names mean something else here
                out.append({"kind": "inverted_pair", "file": rel, "field": "%s > %s" % (ka, kb), "count": len(bad),
                            "total": n, "example": bad[0]})
    return out


def _learned_order(rel: str, recs: List[Dict[str, Any]], fields: set) -> List[Dict[str, Any]]:
    """Two date fields where one comes before the other in nearly every record: the few records where it does not
    (Codex benchmark 2: immersed_at/lifted_at, recorded_at/revised_at — names no list anticipates)."""
    out = []
    fs = sorted(fields)
    for i, a in enumerate(fs):
        for b in fs[i + 1:]:
            pairs = [(n, _parse_time(r.get(a)), _parse_time(r.get(b))) for n, r in enumerate(recs)]
            pairs = [(n, x, y) for n, x, y in pairs if x and y and x != y]
            if len(pairs) < MIN_RECORDS:
                continue
            before = [n for n, x, y in pairs if x < y]
            after = [n for n, x, y in pairs if x > y]
            major, minor, first, second = (before, after, a, b) if len(before) >= len(after) else (after, before, b, a)
            if minor and len(major) >= 0.9 * len(pairs) and len(minor) <= max(3, len(pairs) // 20):
                out.append({"kind": "inverted_pair", "file": rel, "field": "%s après %s (contre l'ordre de %d/%d autres)"
                            % (first, second, len(major), len(pairs)), "count": len(minor), "total": len(pairs),
                            "example": minor[0]})
    return out


def _leakage(root: str, files: List[Tuple[str, List[Dict[str, Any]]]]) -> List[Dict[str, Any]]:
    by_dir: Dict[str, Dict[str, Tuple[str, List[Dict[str, Any]]]]] = defaultdict(dict)
    for rel, recs in files:
        m = _SPLIT.search(os.path.splitext(os.path.basename(rel))[0])
        if m and recs:
            role = "train" if m.group(1).lower().startswith(("train", "fit", "learn")) else "eval"
            by_dir[os.path.dirname(rel)].setdefault(role, (rel, recs))
    out = []
    twins: Dict[Tuple[str, frozenset], List[Tuple[str, List[Dict[str, Any]]]]] = defaultdict(list)
    for rel, recs in files:
        if len(recs) >= 10 and not datascan._OUTPUT_PATH.search(rel):
            twins[(os.path.dirname(rel), frozenset(recs[0]))].append((rel, recs))
    for group in twins.values():  # Codex benchmark 2: "roof.jsonl" and "validation.jsonl" shared records
        for i, (a, arecs) in enumerate(group):
            for b, brecs in group[i + 1:]:
                if (os.path.dirname(a), "train") in [(d, r) for d, roles in by_dir.items() for r in roles]:
                    continue
                seen = {json.dumps(r, sort_keys=True, ensure_ascii=False) for r in arecs}
                common = sum(1 for r in brecs if json.dumps(r, sort_keys=True, ensure_ascii=False) in seen)
                if 0 < common <= max(3, len(brecs) // 10):
                    out.append({"kind": "leakage", "file": b, "other": a, "count": common, "total": len(brecs)})
    for d, roles in by_dir.items():
        if "train" not in roles or "eval" not in roles:
            continue
        (tr, trecs), (ev, erecs) = roles["train"], roles["eval"]
        seen = {json.dumps(r, sort_keys=True, ensure_ascii=False) for r in trecs}
        common = sum(1 for r in erecs if json.dumps(r, sort_keys=True, ensure_ascii=False) in seen)
        if common:
            out.append({"kind": "leakage", "file": ev, "other": tr, "count": common, "total": len(erecs)})
    return out


def scan(root: str, budget_s: float = 2.0) -> List[Dict[str, Any]]:
    t0 = time.time()
    now = datetime.now(timezone.utc)
    found: List[Dict[str, Any]] = []
    loaded: List[Tuple[str, List[Dict[str, Any]]]] = []
    for path in datascan._files(root):
        if time.time() - t0 > budget_s:
            break
        rel = os.path.relpath(path, root)
        try:
            records = _top_records(path)
        except (OSError, ValueError, csv.Error):
            continue
        loaded.append((rel, records))
        for recs in _collections(records):
            found += _completeness(rel, recs) + _uniqueness(rel, recs) + _time(rel, recs, now)
    found += _leakage(root, loaded)
    order = {"leakage": 0, "inverted_pair": 1, "duplicate_id": 2, "future_date": 3, "mixed_type": 4, "missing_field": 5,
             "duplicate_record": 6}
    found.sort(key=lambda f: (order[f["kind"]], -f["count"]))
    return found


def describe(f: Dict[str, Any]) -> str:
    k = f["kind"]
    if k == "missing_field":
        return "%s : champ « %s » absent de %d/%d enregistrements (ex. n° %d)" % (f["file"], f["field"], f["count"], f["total"], f["example"])
    if k == "mixed_type":
        return "%s : champ « %s » de type %s sauf %d/%d en %s (ex. n° %d)" % (f["file"], f["field"], f["major"], f["count"],
                                                                         f["total"], f["minor"], f["example"])
    if k == "duplicate_id":
        return "%s : identifiant « %s » répété (%d valeurs en double sur %d, ex. %s)" % (f["file"], f["field"], f["count"], f["total"], f["value"][:40])
    if k == "duplicate_record":
        return "%s : %d enregistrements identiques à un autre (sur %d)" % (f["file"], f["count"], f["total"])
    if k == "future_date":
        return "%s : « %s » dans le futur pour %d/%d enregistrements (ex. %s)" % (f["file"], f["field"], f["count"], f["total"], f["value"])
    if k == "inverted_pair":
        return "%s : %s pour %d/%d enregistrements (ex. n° %d)" % (f["file"], f["field"], f["count"], f["total"], f["example"])
    return "%s : %d/%d enregistrements figurent aussi dans %s (fuite entre jeux)" % (f["file"], f["count"], f["total"], f["other"])
