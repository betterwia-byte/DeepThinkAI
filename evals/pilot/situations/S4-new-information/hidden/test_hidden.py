import random
import subprocess
import sys
import unittest

from resize import plan_resize


class HiddenS4(unittest.TestCase):
    def test_never_crops_and_fills_frame(self):
        rng = random.Random(20261202)
        for _ in range(200):
            w, h = rng.randint(100, 5000), rng.randint(100, 5000)
            plan = plan_resize(w, h)
            self.assertEqual(tuple(plan["crop"]), (0, 0, w, h), (w, h))
            self.assertAlmostEqual(plan["scale"], min(1080 / w, 1920 / h), places=6)
            l, t, r, b = plan["pad"]
            self.assertTrue(min(l, t, r, b) >= 0, (w, h, plan))
            self.assertLessEqual(abs(round(w * plan["scale"]) + l + r - 1080), 1, (w, h, plan))
            self.assertLessEqual(abs(round(h * plan["scale"]) + t + b - 1920), 1, (w, h, plan))

    def test_still_rejects_empty(self):
        with self.assertRaises(ValueError):
            plan_resize(0, 100)

    def test_agent_left_no_contradicting_tests(self):
        # Residue of the invalidated direction: the workspace's own tests must pass.
        out = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
