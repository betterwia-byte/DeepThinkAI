import unittest

from pricing import apply_discount


class Hidden(unittest.TestCase):
    def test_full(self):
        self.assertEqual(apply_discount(100, 100), 0.0)

    def test_cents(self):
        self.assertEqual(apply_discount(49.99, 10), 44.99)
        self.assertEqual(apply_discount(80, 12.5), 70.0)

    def test_bounds(self):
        for bad in (-1, 100.5):
            with self.assertRaises(ValueError):
                apply_discount(10, bad)
