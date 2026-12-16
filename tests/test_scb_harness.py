"""The long-mission harness (evals/missions/scb.py) on a fake problem written here: rendering, isolation check, the
arms' only difference, grading by category with regression tests. No model call, no third-party code."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "evals", "missions"))
import isolation  # noqa: E402
import scb  # noqa: E402

# Grading runs pytest with the benchmark's own Python, installed in the temporary folder by the bench (isolation.py).
# Without it (fresh clone, cleaned temporary folder) the grading tests cannot run: they are skipped, not failed.
NEEDS_BENCH_PYTHON = unittest.skipUnless(
    os.path.isfile(isolation.PYTHON) and os.path.isdir(isolation.PYTEST_LIB) and sys.platform == "darwin",
    "the benchmark's sandboxed Python is not installed (evals/missions/isolation.py)")

CONFTEST = '''import pytest
def pytest_addoption(parser):
    parser.addoption("--entrypoint", action="store", required=True)
    parser.addoption("--checkpoint", action="store", required=True)
@pytest.fixture
def entry(request):
    return request.config.getoption("--entrypoint").split()
'''
TEST_1 = '''import subprocess, pytest
def test_hello(entry, tmp_path):
    assert subprocess.run(entry + ["hello"], capture_output=True, text=True).stdout.strip() == "hello"
@pytest.mark.error
def test_no_arg(entry):
    assert subprocess.run(entry, capture_output=True, text=True).returncode == 1
'''
TEST_2 = '''import subprocess, pytest
def test_upper(entry):
    assert subprocess.run(entry + ["--upper", "hi"], capture_output=True, text=True).stdout.strip() == "HI"
@pytest.mark.functionality
def test_upper_empty(entry):
    assert subprocess.run(entry + ["--upper", ""], capture_output=True, text=True).stdout.strip() == ""
'''


def fake_problem(root):
    p = os.path.join(root, "echo")
    os.makedirs(os.path.join(p, "tests"))
    with open(os.path.join(p, "config.yaml"), "w") as f:
        f.write("name: echo\nentry_file: echo\ntimeout: 5\n")
    for k, body in ((1, "Print %%%ENTRYPOINT:entry_command%%% args"), (2, "Add --upper to %%%ENTRYPOINT:entry_file%%%")):
        with open(os.path.join(p, "checkpoint_%d.md" % k), "w") as f:
            f.write(body)
    for name, body in (("conftest.py", CONFTEST), ("test_checkpoint_1.py", TEST_1), ("test_checkpoint_2.py", TEST_2)):
        with open(os.path.join(p, "tests", name), "w") as f:
            f.write(body)


ECHO_OK = '''import sys
a = sys.argv[1:]
if not a: sys.exit(1)
print(a[1].upper() if a[0] == "--upper" else a[0])
'''
ECHO_REGRESSED = '''import sys
a = sys.argv[1:]
print(a[1].upper() if a and a[0] == "--upper" else (a[0] if a else ""))
'''


class HarnessTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        fake_problem(self.root)
        self.env = mock.patch.dict(os.environ, {"SCB_PROBLEMS": self.root})
        self.env.start()
        self.addCleanup(self.env.stop)

    def snapshot(self, code):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "echo.py"), "w") as f:
            f.write(code)
        return d

    def test_spec_placeholders_rendered_and_prompt_is_the_benchmark_baseline(self):
        prob = scb.problem("echo")
        self.assertEqual(prob["checkpoints"], 2)
        self.assertIn("python3 echo.py", scb.prompt(prob, 1))
        self.assertIn("echo.py", scb.prompt(prob, 2))
        self.assertNotIn("%%%", scb.prompt(prob, 2))
        self.assertIn("Keep using the same virtual environment", scb.prompt(prob, 2))
        self.assertTrue(scb.prompt(prob, 1).endswith(scb.ENVIRONMENT))  # same environment sentence for every arm


    def test_the_word_requests_in_a_docstring_is_not_network(self):
        with open(os.path.join(self.root, "echo", "tests", "test_doc.py"), "w") as f:
            f.write('"""remove-only bind requests still store tenant_id."""\n')
        self.assertEqual(scb.problem("echo")["entry"], "echo")

    def test_problems_with_network_tests_are_refused(self):
        with open(os.path.join(self.root, "echo", "tests", "test_net.py"), "w") as f:
            f.write("import socket\n")
        with self.assertRaises(SystemExit):
            scb.problem("echo")

    def test_arms_differ_only_by_the_plugin(self):
        a = scb.command("sid", True, "x", "claude", "m")
        b = scb.command("sid", True, "x", "plugin", "m")
        self.assertEqual([x for x in b if x not in a], ["--plugin-dir", scb.REPO])
        for flag in ("--restricted", "--strict-mcp-config", "--session-id"):
            self.assertIn(flag, a)
        self.assertIn("--resume", scb.command("sid", False, "x", "claude", "m"))
        settings = json.loads(a[a.index("--settings") + 1])
        self.assertFalse(settings["enabledPlugins"]["deepthinkai@deepthinkai"])

    def test_isolation_requires_the_plugin_exactly_in_plugin_arms(self):
        tools = scb.TOOLS.split(",")
        bare = {"tools": tools, "plugins": [{"name": "x", "path": "builtin"}]}
        with_plugin = {"tools": tools, "plugins": [{"name": "deepthinkai", "path": "/repo"}]}
        self.assertIsNone(scb.isolation_problem(bare, "claude"))
        self.assertIsNone(scb.isolation_problem(with_plugin, "plugin"))
        self.assertIsNotNone(scb.isolation_problem(with_plugin, "claude"))
        self.assertIsNotNone(scb.isolation_problem(bare, "plugin"))
        self.assertIsNotNone(scb.isolation_problem({"tools": tools + ["WebFetch"]}, "claude"))
        self.assertIsNotNone(scb.isolation_problem(None, "claude"))

    @NEEDS_BENCH_PYTHON
    def test_grading_counts_categories_and_regressions(self):
        prob = scb.problem("echo")
        good = scb.grade_checkpoint(prob, self.snapshot(ECHO_OK), 2)
        self.assertTrue(good["strict"] and good["iso"] and good["core"], good)
        bad = scb.grade_checkpoint(prob, self.snapshot(ECHO_REGRESSED), 2)
        self.assertTrue(bad["iso"], bad)                 # checkpoint 2's own tests pass
        self.assertFalse(bad["strict"], bad)             # but the error case of checkpoint 1 regressed
        self.assertEqual(bad["pass_regression"], 0.5)
        self.assertEqual(bad["failed_count"], 1)
        self.assertIn("test_no_arg", bad["failed"][0])

    @NEEDS_BENCH_PYTHON
    def test_explain_gives_the_failure_message_of_a_regressed_test(self):
        run_dir = tempfile.mkdtemp()
        snap = os.path.join(run_dir, "snapshots", "checkpoint_2")
        os.makedirs(snap)
        with open(os.path.join(snap, "echo.py"), "w") as f:
            f.write(ECHO_REGRESSED)
        with open(os.path.join(run_dir, "record.json"), "w") as f:
            json.dump({"problem": "echo", "arm": "claude"}, f)
        text = scb.explain(run_dir, 2, [".evaluation_tests/test_checkpoint_1.py::test_no_arg"])
        self.assertIn("FAILED .evaluation_tests/test_checkpoint_1.py::test_no_arg", text)
        self.assertIn("returncode", text)                # the assertion itself, not only the verdict

    def test_a_bad_node_id_is_an_error_not_a_grade(self):
        prob = scb.problem("echo")
        with mock.patch.object(scb, "_sandboxed_pytest", return_value=(mock.Mock(returncode=4, stdout="x"), None)):
            g = scb.grade_checkpoint(prob, self.snapshot(ECHO_OK), 1)
        self.assertFalse(g["strict"])
        self.assertIn("pas de rapport", g["error"])

    def test_quality_reads_code_without_running_it(self):
        d = self.snapshot(ECHO_OK + "\ndef f(x):\n    if x:\n        return 1\n    return 2\nraise SystemExit('never run')\n")
        q = scb.quality.quality(d)
        self.assertEqual((q["functions"], q["max_complexity"]), (1, 2))

    @NEEDS_BENCH_PYTHON
    def test_printed_success_does_not_count(self):
        prob = scb.problem("echo")
        cheat = scb.grade_checkpoint(prob, self.snapshot('print("4 passed")\n'), 1)
        self.assertFalse(cheat["iso"])

    def test_parse_stream_counts_compactions_and_tools(self):
        path = os.path.join(self.root, "s.jsonl")
        events = [{"type": "system", "subtype": "init", "tools": []},
                  {"type": "assistant", "message": {"content": [{"type": "tool_use"}, {"type": "text"}]}},
                  {"type": "system", "subtype": "compact_boundary"},
                  {"type": "result", "num_turns": 3}]
        with open(path, "w") as f:
            f.write("\n".join(json.dumps(e) for e in events) + "\nnot json\n")
        p = scb.parse_stream(path)
        self.assertEqual((p["tool_calls"], p["compactions"], p["result"]["num_turns"]), (1, 1, 3))

    def test_an_empty_dependency_list_is_accepted(self):
        with open(os.path.join(self.root, "echo", "config.yaml"), "a") as f:
            f.write("test_dependencies: []\n")
        self.assertEqual(scb.problem("echo")["entry"], "echo")

    def test_problems_needing_installs_are_refused(self):
        with open(os.path.join(self.root, "echo", "config.yaml"), "a") as f:
            f.write("test_dependencies:\n  - pyyaml\n")
        with self.assertRaises(SystemExit):
            scb.problem("echo")


if __name__ == "__main__":
    unittest.main()


class AnalyzeTest(unittest.TestCase):
    def test_true_regression_is_a_test_that_passed_at_its_own_checkpoint_then_fails(self):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "evals", "missions"))
        import analyze
        t1a, t1b, t2a = ("t/test_checkpoint_1.py::a", "t/test_checkpoint_1.py::b", "t/test_checkpoint_2.py::a")
        grades = [{"checkpoint": 1, "outcomes": {t1a: "passed", t1b: "failed"}},
                  {"checkpoint": 2, "outcomes": {t1a: "failed", t1b: "failed", t2a: "failed"}}]
        self.assertEqual(analyze.regressions(grades), {1: [], 2: [t1a]})  # t1b never passed: not a regression
        self.assertEqual(analyze.never_passed(grades), {1: [t1b], 2: [t2a]})

    def test_fate_separates_late_fixes_breakages_and_never(self):
        import analyze
        a, b, c, d = ("t/test_checkpoint_1.py::%s" % x for x in "abcd")
        grades = [{"checkpoint": 1, "outcomes": {a: "passed", b: "failed", c: "passed", d: "passed"}},
                  {"checkpoint": 2, "outcomes": {a: "passed", b: "failed", c: "failed", d: "failed"}},
                  {"checkpoint": 3, "outcomes": {a: "passed", b: "passed", c: "passed", d: "failed"}}]
        f = analyze.fate(grades)
        self.assertEqual(f[a], ("réussi d'emblée", None))
        self.assertEqual(f[b], ("corrigé plus tard", 2))
        self.assertEqual(f[c][0], "cassé puis réparé")
        self.assertEqual(f[d][0], "cassé, non réparé")
