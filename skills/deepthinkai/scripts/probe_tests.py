"""Tests that cannot fail, found by reading their code (Python ast; JS/TS by pattern). No model call, no execution.

What it reports, per file: test functions with no assertion at all, assertions of a constant (`assert True`,
`assertEqual(x, x)`), a body whose failures are swallowed (`try: … except: pass`), and how many tests are skipped
unconditionally. Method from the test-smell literature (tsDetect, PyNose: "Empty/Unknown Test", "Redundant
Assertion", "Exception Catching Throwing"), reduced to the cases with a low false-alarm rate.

Used on a cloned or downloaded tree (hook.py post) and on a test file Claude has just written (hook.py post, Write/Edit):
"tests pass" means little when the tests cannot fail.
"""
from __future__ import annotations

import ast
import os
import re
import time
from typing import Any, Dict, Iterator, List, Optional

_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".tox", "site-packages"}
_PY_TEST = re.compile(r"^(?:test_.*|.*_test)\.py$")
_JS_TEST = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$")
MAX_FILES = 300
_NO_RAISE_NAME = re.compile(r"(?i)runs?(?:_on|_without|_cleanly|_ok|$)|executes|starts?_up|loads?(?:_ok|$)|no_?op|not?_raise|doesnt_raise|does_not_(?:raise|crash|fail)|smoke|imports?$|accepts?|"
                            r"allows?|tolerat|swallow|non_fatal|suppress|survives|is_bounded|does_not_wait|ignored?$")
_ASSERT_CALL = re.compile(r"^(?:assert\w*|fail\w*|expect\w*|raises|check\w*|verify\w*|should\w*|ok|equal|deepEqual|"
                          r"strictEqual|throws|rejects|match\w*)$", re.I)


def test_files(root: str) -> Iterator[str]:
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP_DIRS and not d.startswith("."))
        for f in sorted(fn):
            if _PY_TEST.match(f) or _JS_TEST.search(f):
                n += 1
                yield os.path.join(dp, f)
                if n >= MAX_FILES:
                    return


def _name(call: ast.Call) -> str:
    f = call.func
    return (f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else "").lstrip("_")


def _calls(node: ast.AST) -> Iterator[str]:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            yield _name(sub)


def _literals(fn: ast.AST) -> Dict[str, str]:
    """Names assigned once, to a literal only, in the test (expected = 'cardioid: 2')."""
    seen: Dict[str, Any] = {}
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Assign):
            for t in sub.targets:
                if isinstance(t, ast.Name):
                    seen[t.id] = ast.dump(sub.value) if isinstance(sub.value, ast.Constant) and t.id not in seen else None
    return {k: v for k, v in seen.items() if v}


_COPY_CALLS = {"dict", "list", "tuple", "set", "copy", "deepcopy", "sorted"}


def _copies(fn: ast.AST) -> Dict[str, str]:
    """reference = dict(actual), expected = actual.copy(): the name is the same value as another name."""
    out: Dict[str, str] = {}
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name):
            v = sub.value
            src = None
            if isinstance(v, ast.Name):
                src = v.id
            elif isinstance(v, ast.Call) and len(v.args) == 1 and isinstance(v.args[0], ast.Name) and _name(v) in _COPY_CALLS:
                src = v.args[0].id
            elif isinstance(v, ast.Call) and not v.args and isinstance(v.func, ast.Attribute) and v.func.attr == "copy" \
                    and isinstance(v.func.value, ast.Name):
                src = v.func.value.id
            if src:
                out[sub.targets[0].id] = src
    return out


def _alias_same(a: ast.AST, b: ast.AST, copies: Dict[str, str]) -> bool:
    return isinstance(a, ast.Name) and isinstance(b, ast.Name) and (copies.get(a.id) == b.id or copies.get(b.id) == a.id)


def _const_dump(node: ast.AST, lits: Dict[str, str]) -> Optional[str]:
    if isinstance(node, ast.Constant):
        return ast.dump(node)
    if isinstance(node, ast.Name):
        return lits.get(node.id)
    return None


def _assertions(fn: ast.AST, helpers: frozenset = frozenset()) -> List[Optional[str]]:
    """Every assertion of a test: None when it checks something, a short text when it can only pass."""
    out: List[Optional[str]] = []
    lits = _literals(fn)
    copies = _copies(fn)
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Assert):
            t = sub.test
            if isinstance(t, ast.Constant):
                out.append("assert %r" % (t.value,) if t.value else None)  # assert False is a real failure
            elif isinstance(t, ast.Compare) and len(t.comparators) == 1 and (
                    _same(t.left, t.comparators[0]) or _alias_same(t.left, t.comparators[0], copies)):
                out.append("assert x == x")
            elif isinstance(t, ast.Compare) and len(t.comparators) == 1 and isinstance(t.ops[0], ast.Eq) and \
                    _const_dump(t.left, lits) and _const_dump(t.left, lits) == _const_dump(t.comparators[0], lits):
                out.append("assert <littéral> == <même littéral>")
            else:
                out.append(None)
        elif isinstance(sub, ast.Call):
            name = _name(sub)
            if name in helpers:
                out.append(None)
                continue
            if not _ASSERT_CALL.match(name):
                continue
            args = sub.args
            if name in ("assertTrue", "assertIsNotNone") and args and isinstance(args[0], ast.Constant) and args[0].value:
                out.append("%s(%r)" % (name, args[0].value))
            elif name in ("assertEqual", "assertEquals", "assertIs") and len(args) >= 2 and (
                    _same(args[0], args[1]) or _alias_same(args[0], args[1], copies) or (_const_dump(args[0], lits) and _const_dump(args[0], lits) == _const_dump(args[1], lits))):
                out.append("%s(x, x)" % name)
            else:
                out.append(None)
    return out


def _same(a: ast.AST, b: ast.AST) -> bool:
    """x == x on the same expression; not make().x == make().x (two objects built: a real check)."""
    return ast.dump(a) == ast.dump(b) and not any(isinstance(n, ast.Call) for n in ast.walk(a))


def _swallowed(fn: ast.AST) -> bool:
    """Every assertion sits in a try whose handler catches everything and does nothing."""
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Try) and any(
                (h.type is None or (isinstance(h.type, ast.Name) and h.type.id in ("Exception", "BaseException",
                                                                                  "AssertionError")))
                and all(isinstance(s, (ast.Pass, ast.Expr)) and not isinstance(getattr(s, "value", None), ast.Call)
                        for s in h.body)
                for h in sub.handlers):
            inner = list(_calls(ast.Module(body=sub.body, type_ignores=[])))
            if any(isinstance(x, ast.Assert) for s in sub.body for x in ast.walk(s)) or any(_ASSERT_CALL.match(c) for c in inner):
                return True
    return False


def _skipped_unconditionally(fn: ast.AST) -> bool:
    for d in getattr(fn, "decorator_list", []):
        src = ast.dump(d)
        if ("'skip'" in src and "skipIf" not in src and "skipUnless" not in src) or "'skip'" in src and isinstance(d, ast.Attribute):
            return True
    return False


def scan_python(path: str, text: str) -> Dict[str, Any]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return {}
    defs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    tests = [n for n in defs if n.name.startswith("test")]
    local = os.path.dirname(path)
    imported = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
                and (n.level or n.module == "conftest" or os.path.isfile(os.path.join(local, (n.module or "").replace(".", "/") + ".py")))
                for a in n.names}  # helpers of the test suite itself (conftest, utils next to the tests): trusted to check
    helpers = frozenset({n.name.lstrip("_") for n in defs if not n.name.startswith("test") and _assertions(n)}
                        | {i.lstrip("_") for i in imported})
    out: Dict[str, Any] = {"file": path, "tests": len(tests), "no_assert": [], "constant": [], "swallowed": [], "skipped": 0}
    for fn in tests:
        if _skipped_unconditionally(fn) or any(isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)
                                               and _name(st.value) in ("skip", "skipTest") for st in fn.body):
            out["skipped"] += 1
            continue
        checks = _assertions(fn, helpers)
        if not checks:
            if not _NO_RAISE_NAME.search(fn.name):  # "test_none_is_a_noop": passing means not raising
                out["no_assert"].append(fn.name)
        elif all(c is not None for c in checks):
            out["constant"].append("%s (%s)" % (fn.name, checks[0][:60]))
        elif _swallowed(fn):
            out["swallowed"].append(fn.name)
    return out


_JS_BLOCK = re.compile(r"\b(?:it|test)\s*\(\s*(['\"`])(.+?)\1\s*,\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>\s*\{", re.S)


def scan_js(path: str, text: str) -> Dict[str, Any]:
    """Pattern-level only, so only the coarse case: test blocks and not one assertion in the whole file (block-level
    reading was fooled by test code quoted in strings, 09/12)."""
    blocks = _JS_BLOCK.findall(text)
    out: Dict[str, Any] = {"file": path, "tests": len(blocks), "no_assert": [], "constant": [], "swallowed": [],
                           "skipped": len(re.findall(r"\b(?:it|test|describe)\.skip\s*\(|\bxit\s*\(", text))}
    if blocks and not re.search(r"\b(?:expect|assert\w*|should)\b|\bt\.(?:is|ok|deepEqual|true|false|throws|equal)\b", text):
        out["no_assert"] = [b[1][:60] for b in blocks]
    return out


def scan_file(path: str) -> Dict[str, Any]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read(400_000)
    except OSError:
        return {}
    return scan_python(path, text) if path.endswith(".py") else scan_js(path, text)


def _reportable(r: Dict[str, Any], strict: bool) -> bool:
    """Constant and swallowed assertions are always reported. A test with no assertion can still fail by raising, so
    on someone else's tree it is reported only when a whole file is like that, or half of it is skipped; on a file
    Claude has just written (strict), every one is reported."""
    if r["constant"] or r["swallowed"]:
        return True
    n = r["tests"] - r["skipped"]
    if strict:
        return bool(r["no_assert"])
    return (n >= 1 and len(r["no_assert"]) == n) or (r["tests"] >= 4 and r["skipped"] * 2 >= r["tests"])


def scan(root: str, strict: bool = False, budget_s: float = 2.0) -> List[Dict[str, Any]]:
    """Test files whose tests cannot fail. Measured 09/12 on 29 third-party repositories (47 101 tests): 0 file
    reported after the fixes listed in tests/test_probes_2026_12_09.py (161 before)."""
    found = []
    t0 = time.time()
    paths = [root] if os.path.isfile(root) else test_files(root)
    for path in paths:
        if time.time() - t0 > budget_s:
            break
        r = scan_file(path)
        if not r or not r["tests"] or not _reportable(r, strict):
            continue
        weak = len(r["no_assert"]) + len(r["constant"]) + len(r["swallowed"])
        found.append({**r, "file": os.path.relpath(path, root) if os.path.isdir(root) else path, "weak": weak})
    found.sort(key=lambda f: (-len(f["constant"]) - len(f["swallowed"]), -f["weak"]))
    return found


def describe(f: Dict[str, Any]) -> str:
    parts = []
    if f["no_assert"]:
        parts.append("%d sans aucune assertion (%s)" % (len(f["no_assert"]), ", ".join(f["no_assert"][:3])))
    if f["constant"]:
        parts.append("%d n'affirment qu'une constante (%s)" % (len(f["constant"]), ", ".join(f["constant"][:2])))
    if f["swallowed"]:
        parts.append("%d avalent leurs propres échecs (try/except: pass) (%s)" % (len(f["swallowed"]), ", ".join(f["swallowed"][:2])))
    if f["skipped"]:
        parts.append("%d ignorés sans condition" % f["skipped"])
    return "%s : sur %d tests, %s" % (f["file"], f["tests"], " ; ".join(parts))
