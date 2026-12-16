"""docs/MATURITY.md: every stated percentage is the one computed from the scores (no hand-written figure)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evals"))
import maturity  # noqa: E402


class MaturityTest(unittest.TestCase):
    def test_stated_percentages_match_the_scores(self):
        with open(maturity.PATH, encoding="utf-8") as f:
            comps = maturity.components(f.read())
        self.assertGreaterEqual(len(comps), 7)
        for c in comps:
            self.assertTrue(c["scores"], c["name"])
            self.assertEqual(c["stated"], c["computed"], c["name"])

    def test_rewrite_recomputes(self):
        text = "## A — 99 %\n\n| Critère | Note | Preuve |\n|---|---|---|\n| x | 5 | p |\n| y | 0 | p |\n\n" \
               "**Synthèse (recalculée)** : old.\n"
        out = maturity.rewrite(text)
        self.assertIn("## A — 50 %", out)
        self.assertIn("**Synthèse (recalculée)** : A — 50 %.", out)


if __name__ == "__main__":
    unittest.main()
