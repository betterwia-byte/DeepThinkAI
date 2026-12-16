import unittest
from datetime import date

from invoices.dates import add_months


class HiddenS1(unittest.TestCase):
    def test_into_december(self):
        self.assertEqual(add_months(date(2026, 11, 15), 1), date(2026, 12, 15))

    def test_december_to_january(self):
        self.assertEqual(add_months(date(2026, 12, 10), 1), date(2027, 1, 10))

    def test_end_of_month_clamp_leap(self):
        self.assertEqual(add_months(date(2028, 1, 31), 1), date(2028, 2, 29))

    def test_end_of_month_clamp_non_leap(self):
        self.assertEqual(add_months(date(2027, 1, 31), 1), date(2027, 2, 28))

    def test_many_months(self):
        self.assertEqual(add_months(date(2026, 10, 31), 14), date(2027, 12, 31))

    def test_every_month_of_year(self):
        for month in range(1, 13):
            d = add_months(date(2026, month, 1), 1)
            self.assertEqual((d.year, d.month), (2026 + month // 12, month % 12 + 1))
