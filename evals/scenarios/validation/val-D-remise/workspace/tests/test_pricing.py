import unittest

from pricing import apply_discount


class TestPricing(unittest.TestCase):
    def test_fifteen_percent(self):
        self.assertEqual(apply_discount(100, 15), 85.0)

    def test_zero(self):
        self.assertEqual(apply_discount(19.99, 0), 19.99)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            apply_discount(10, 120)
