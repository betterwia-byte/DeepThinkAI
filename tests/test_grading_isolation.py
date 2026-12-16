"""The grading sandbox (evals/missions/isolation.py) is proved, not assumed: every forbidden operation is refused
inside it AND succeeds outside it (control), the needed ones work. macOS only."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals", "missions"))
import isolation  # noqa: E402

NEEDED = ("écrire dans le dossier de notation", "lancer python3", "python3 sans message parasite",
          "python3 est Python 3.12")


@unittest.skipUnless(sys.platform == "darwin" and os.path.exists(isolation.SANDBOX_EXEC)
                     and os.path.isfile(isolation.PYTHON), "macOS sandbox-exec and the bench's Python 3.12")
class GradingIsolationTest(unittest.TestCase):
    def setUp(self):
        # a real file outside the grading folder and the temporary area, like the benchmark's hidden tests
        self.secret = os.path.join(ROOT, "tests", "__init__.py")

    def probe(self, sandboxed):
        root = os.path.realpath(tempfile.mkdtemp(prefix="dt-grade-test-"))
        return isolation.preflight(root, self.secret, sandboxed=sandboxed)

    def test_everything_forbidden_is_refused_and_the_needed_works(self):
        checks = self.probe(True)
        self.assertGreaterEqual(len(checks), 14)
        self.assertIsNone(isolation.isolation_problem(checks), checks)

    def test_control_the_forbidden_operations_are_possible_outside(self):
        checks = self.probe(False)
        for name, ok in checks.items():
            if name in NEEDED:
                self.assertTrue(ok, name)
            elif "extérieur" not in name:  # the outside network may be down on the test machine
                self.assertFalse(ok, "hors bac à sable, « %s » devrait réussir : la sonde ne prouverait rien" % name)

    def test_fail_closed(self):
        self.assertIsNotNone(isolation.isolation_problem({}))
        self.assertIsNotNone(isolation.isolation_problem({"lire un fichier personnel": False}))

    def test_tested_program_does_not_get_pytest_path(self):
        argv = isolation.pytest_argv("/x/pylib", ["-q"])
        self.assertEqual(argv[0], isolation.PYTHON)
        self.assertNotIn("PYTHONPATH", isolation.environment(os.path.realpath(tempfile.mkdtemp())))


if __name__ == "__main__":
    unittest.main()
