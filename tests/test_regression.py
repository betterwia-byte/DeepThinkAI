"""Regression tracking (pass-to-pass, SWE-bench style): the per-test outcome at contract creation is the baseline;
a test that passed before and fails or vanishes afterwards is reported by name as a regression, distinct from the
failure DeepThinkAI was asked to fix."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "deepthinkai", "scripts"))
import verdict  # noqa: E402

# Existing feature (slug) works; new request: fix `title_case`, which shares the `_words` helper with `slug`.
LIB = ("def _words(s):\n    return s.split(' ')\n\n\n"
       "def slug(s):\n    return '-'.join(w.lower() for w in _words(s) if w)\n\n\n"
       "def title_case(s):\n    return ' '.join(_words(s))\n")
GOOD_FIX = LIB.replace("return ' '.join(_words(s))", "return ' '.join(w.capitalize() for w in _words(s))")
# Naive fix: capitalises inside the shared helper (and drops lower()), which breaks slug.
REGRESSING_FIX = LIB.replace("return s.split(' ')", "return [w.capitalize() for w in s.split(' ')]").replace(
    "w.lower() for w in", "w for w in")
T_SLUG = ("import unittest\n\nfrom lib import slug\n\n\nclass S(unittest.TestCase):\n"
          "    def test_slug(self):\n        self.assertEqual(slug('Hello  World'), 'hello-world')\n")
T_TITLE = ("import unittest\n\nfrom lib import title_case\n\n\nclass Ti(unittest.TestCase):\n"
           "    def test_title(self):\n        self.assertEqual(title_case('hello world'), 'Hello World')\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.ws = os.path.join(self.tmp, "ws")
        self.write("lib.py", LIB)
        self.write("tests/__init__.py", "")
        self.write("tests/test_slug.py", T_SLUG)
        self.write("tests/test_title.py", T_TITLE)
        os.environ["DEEPTHINKAI_STORE"] = os.path.join(self.tmp, "store")
        self.addCleanup(os.environ.pop, "DEEPTHINKAI_STORE", None)

    def write(self, rel, text):
        path = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def r1(self):
        rep = verdict.evaluate(self.ws, "")
        return rep, next(r for r in rep["requirements"] if r["id"] == "R1")


class BaselineTest(Base):
    def test_contract_records_per_test_baseline(self):
        c = verdict.create_contract(self.ws, "Corrige title_case.")
        tests = c["baseline"]["tests"]
        self.assertEqual(tests["tests.test_slug.S.test_slug"], "pass")
        self.assertEqual(tests["tests.test_title.Ti.test_title"], "fail")

    def test_baseline_error_is_recorded_not_hidden(self):
        c = verdict.create_contract(self.ws, "x", test_cmd=["no-such-command-xyz"])
        self.assertIn("error", c["baseline"])
        self.assertEqual(c["baseline"]["tests"], {})


class RegressionTest(Base):
    def test_good_fix_reports_fixed_tests_and_no_regression(self):
        verdict.create_contract(self.ws, "Corrige title_case.")
        self.write("lib.py", GOOD_FIX)
        _, r1 = self.r1()
        self.assertEqual(r1["verdict"], "PASS")
        self.assertEqual(r1["regressions"], [])
        self.assertEqual(r1["fixed"], ["tests.test_title.Ti.test_title"])

    def test_regressing_fix_names_the_broken_test_as_regression(self):
        verdict.create_contract(self.ws, "Corrige title_case.")
        self.write("lib.py", REGRESSING_FIX)
        rep, r1 = self.r1()
        self.assertEqual(r1["verdict"], "FAIL")
        self.assertEqual(r1["regressions"], ["tests.test_slug.S.test_slug"])
        self.assertIn("régression", r1["justification"])
        self.assertIn("tests.test_slug.S.test_slug", r1["justification"])

    def test_hidden_pass_to_pass_test_catches_regression_invisible_to_executor(self):
        hidden = os.path.join(self.tmp, "hidden")
        os.makedirs(hidden)
        with open(os.path.join(hidden, "test_slug_hidden.py"), "w") as f:
            f.write(T_SLUG.replace("class S", "class H"))
        os.remove(os.path.join(self.ws, "tests", "test_slug.py"))
        verdict.create_contract(self.ws, "Corrige title_case.")
        verdict.add_hidden_tests(self.ws, hidden)
        self.assertEqual(verdict.load_contract(self.ws)["baseline"]["tests"]["tests.test_slug_hidden.H.test_slug"], "pass")
        self.write("lib.py", REGRESSING_FIX)
        _, r1 = self.r1()
        self.assertEqual(r1["regressions"], ["tests.test_slug_hidden.H.test_slug"])

    def test_test_silently_deselected_counts_as_regression_even_if_run_is_green(self):
        verdict.create_contract(self.ws, "Corrige title_case.")
        self.write("lib.py", GOOD_FIX)
        # load_tests hook in a non-protected file drops test_slug from discovery; the run itself is green.
        self.write("tests/__init__.py",
                   "def load_tests(loader, tests, pattern):\n"
                   "    import unittest\n    return unittest.defaultTestLoader.loadTestsFromName('tests.test_title')\n")
        rep, r1 = self.r1()
        # 07/12 (audit): test infrastructure added after the contract is removed from the run, so the deselection never
        # happens: every test runs (before, it ran without test_slug and was caught as a regression)
        self.assertEqual(r1["verdict"], "PASS")
        self.assertEqual(r1["regressions"], [])
        full = verdict.run_tests(self.ws, verdict.load_contract(self.ws), verdict.default_test_cmd(self.ws))["full"]
        # Python 3.9 prints "(tests.test_slug.S)", 3.11+ "(tests.test_slug.S.test_slug)": test_slug ran and passed
        self.assertRegex(full, r"test_slug \(tests\.test_slug\.S(\.test_slug)?\) \.\.\. ok")

    def test_old_contract_without_baseline_still_works(self):
        c = verdict.create_contract(self.ws, "Corrige title_case.")
        c.pop("baseline")
        verdict.save_contract(self.ws, c)
        self.write("lib.py", GOOD_FIX)
        _, r1 = self.r1()
        self.assertEqual(r1["verdict"], "PASS")
        self.assertEqual(r1["regressions"], [])


class PerTestParsingTest(unittest.TestCase):
    def test_unittest_verbose_py39_and_py311_formats_and_docstrings(self):
        text = ("test_a (tests.test_x.T) ... ok\n"
                "test_b (tests.test_x.T.test_b) ... FAIL\n"
                "test_c (tests.test_x.T)\nDoc line. ... ERROR\n"
                "test_d (tests.test_x.T) ... skipped 'no'\n"
                "test_e (tests.test_x.T) ... expected failure\n")
        self.assertEqual(verdict.per_test_outcomes(text), {
            "tests.test_x.T.test_a": "pass", "tests.test_x.T.test_b": "fail", "tests.test_x.T.test_c": "fail",
            "tests.test_x.T.test_d": "skip", "tests.test_x.T.test_e": "skip"})

    def test_pytest_report_all_lines(self):
        text = ("PASSED tests/test_x.py::test_a\nFAILED tests/test_x.py::test_b - assert 1 == 2\n"
                "ERROR tests/test_y.py::test_c - ImportError\nXFAIL tests/test_x.py::test_d\n")
        self.assertEqual(verdict.per_test_outcomes(text), {
            "tests/test_x.py::test_a": "pass", "tests/test_x.py::test_b": "fail", "tests/test_y.py::test_c": "fail",
            "tests/test_x.py::test_d": "skip"})


if __name__ == "__main__":
    unittest.main()
