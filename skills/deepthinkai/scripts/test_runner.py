"""Runs a Python test suite for the evidence contract and writes the counted result to a file outside the project copy.

  python3 test_runner.py RESULT_PATH TOKEN unittest|pytest [ARGS...]

Audit 07/12 (Sonnet, security): R1 trusted the text of the run, so code under test could print "Ran 1 test … OK" and
leave with os._exit(0): broken code got PASS. Here the result comes from the test framework's own counters, is written
only once the suite has finished, and carries a random token; a run that stops early leaves no result (verdict FAIL).
Limit: code that deliberately searches this process for the token could still forge the file; that is no longer an
accident of output, it is a visible attack on the checker.
"""
import json
import os
import sys


def _write(path, token, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({**data, "token": token}, f)
    os.replace(tmp, path)


def _unittest(args):
    import unittest
    start, top = ".", None
    rest = list(args)
    if rest[:1] == ["discover"]:
        rest = rest[1:]
    i = 0
    while i < len(rest):
        if rest[i] == "-s":
            start, i = rest[i + 1], i + 2
        elif rest[i] == "-t":
            top, i = rest[i + 1], i + 2
        else:
            i += 1
    suite = unittest.defaultTestLoader.discover(start, top_level_dir=top)
    outcomes = {}

    class Result(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            outcomes[test.id()] = "pass"

        def addFailure(self, test, err):
            super().addFailure(test, err)
            outcomes[test.id()] = "fail"

        def addError(self, test, err):
            super().addError(test, err)
            outcomes[test.id()] = "fail"

        def addSkip(self, test, reason):
            super().addSkip(test, reason)
            outcomes[test.id()] = "skip"

        def addExpectedFailure(self, test, err):
            super().addExpectedFailure(test, err)
            outcomes[test.id()] = "skip"

        def addUnexpectedSuccess(self, test):
            super().addUnexpectedSuccess(test)
            outcomes[test.id()] = "fail"

    res = unittest.TextTestRunner(stream=sys.stderr, verbosity=2, resultclass=Result).run(suite)
    return {"ran": res.testsRun, "failed": len(res.failures) + len(res.errors) + len(res.unexpectedSuccesses),
            "skipped": len(res.skipped) + len(res.expectedFailures), "outcomes": outcomes}


def _pytest(args):
    import pytest
    outcomes = {}

    class Collector:
        def pytest_runtest_logreport(self, report):
            if report.when == "call" or report.outcome != "passed":
                state = "skip" if report.skipped else "pass" if report.passed else "fail"
                if outcomes.get(report.nodeid) != "fail":
                    outcomes[report.nodeid] = state

    code = pytest.main(list(args), plugins=[Collector()])
    return {"ran": len(outcomes), "failed": sum(v == "fail" for v in outcomes.values()),
            "skipped": sum(v == "skip" for v in outcomes.values()), "outcomes": outcomes, "exit": int(code)}


def main():
    path, token, kind = sys.argv[1], sys.argv[2], sys.argv[3]
    args = sys.argv[4:]
    del sys.argv[1:]  # the tests never see where the result goes
    sys.path[0] = os.getcwd()  # like `python -m`: the project, not DeepThinkAI's own modules
    data = _unittest(args) if kind == "unittest" else _pytest(args)
    _write(path, token, data)
    return 0 if data["failed"] == 0 and data["ran"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
