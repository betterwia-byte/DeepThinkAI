import unittest

from calendar_utils import days_in_month


class TestDays(unittest.TestCase):
    def test_january(self):
        self.assertEqual(days_in_month(2023, 1), 31)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            days_in_month(2023, 13)
