import unittest

from resize import plan_resize


class ResizeTest(unittest.TestCase):
    def test_landscape_is_padded_not_cropped(self):
        plan = plan_resize(1920, 1080)
        self.assertEqual(plan["crop"], (0, 0, 1920, 1080))
        self.assertGreater(plan["pad"][1], 0)

    def test_exact_ratio_unchanged(self):
        plan = plan_resize(1080, 1920)
        self.assertEqual(plan["crop"], (0, 0, 1080, 1920))
        self.assertAlmostEqual(plan["scale"], 1.0)

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            plan_resize(0, 100)


if __name__ == "__main__":
    unittest.main()
