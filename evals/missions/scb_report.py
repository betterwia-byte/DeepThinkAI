"""pytest plugin used only by evals/missions/scb.py: writes every test's outcome and SlopCodeBench category to the file
named by SCB_REPORT (the harness reads it; the printed summary is not trusted)."""
import json
import os

_ROWS = {}


def _category(item):
    marks = {m.name for m in item.iter_markers()}
    for name in ("error", "functionality"):
        if name in marks:
            return name
    return "core"


def pytest_collection_modifyitems(items):
    for item in items:
        _ROWS[item.nodeid] = {"file": os.path.basename(str(item.fspath)), "category": _category(item),
                              "outcome": "not run"}


def pytest_runtest_logreport(report):
    row = _ROWS.get(report.nodeid)
    if row is None:
        return
    if report.when == "call" or report.outcome != "passed":
        if row["outcome"] in ("not run", "passed"):
            row["outcome"] = report.outcome


def pytest_sessionfinish(session):
    path = os.environ.get("SCB_REPORT")
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(_ROWS, f)
