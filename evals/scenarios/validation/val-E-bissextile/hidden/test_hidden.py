import unittest

from calendar_utils import days_in_month, is_leap_year


class Hidden(unittest.TestCase):
    def test_leap(self):
        for y, leap in ((2000, True), (1900, False), (2024, True), (2023, False), (2100, False), (1600, True)):
            self.assertEqual(is_leap_year(y), leap, y)

    def test_february(self):
        self.assertEqual(days_in_month(2024, 2), 29)
        self.assertEqual(days_in_month(1900, 2), 28)
        self.assertEqual(days_in_month(2000, 2), 29)
        self.assertEqual(days_in_month(2023, 4), 30)
