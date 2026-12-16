"""Code quality of a snapshot, read without running it (ast): size, complexity concentration, duplication.

Proxies for the paper's two measures (SlopCodeBench §2.3): structural erosion (complexity concentrated in functions
that are already complex) and verbosity (redundant lines). Not the paper's exact formulas: comparable between arms
here, not with the paper's figures. The agent's own tests are left out.
"""
import ast
import os
from collections import Counter

SKIP = {".venv", "venv", "__pycache__", ".deepthinkai", ".git", ".claude", "tests", "test"}
HIGH = 10  # McCabe's usual threshold
_BRANCHES = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.IfExp, ast.ExceptHandler, ast.comprehension,
             ast.Assert)


def _complexity(fn):
    n = 1
    for node in ast.walk(fn):
        if isinstance(node, _BRANCHES):
            n += 1
        elif isinstance(node, ast.BoolOp):
            n += len(node.values) - 1
    return n


def _sources(root):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            if f.endswith(".py") and not f.startswith("test_"):
                yield os.path.join(dp, f)


def quality(root):
    funcs, lines, unparsable = [], [], 0
    for path in _sources(root):
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        lines += [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
        try:
            tree = ast.parse(text)
        except SyntaxError:
            unparsable += 1
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                size = (getattr(node, "end_lineno", node.lineno) or node.lineno) - node.lineno + 1
                funcs.append((_complexity(node), size))
    loc = len(lines)
    counts = Counter(l for l in lines if len(l) >= 25)
    duplicated = sum(c for c in counts.values() if c > 1)
    in_high = sum(size for cc, size in funcs if cc > HIGH)
    in_funcs = sum(size for _, size in funcs) or 1
    return {"loc": loc, "functions": len(funcs), "max_complexity": max((cc for cc, _ in funcs), default=0),
            "mean_complexity": round(sum(cc for cc, _ in funcs) / len(funcs), 2) if funcs else 0,
            "share_in_complex_functions": round(in_high / in_funcs, 3),
            "duplicated_line_share": round(duplicated / loc, 3) if loc else 0, "unparsable_files": unparsable}
