import unittest

from billing.days import billable_days


class T(unittest.TestCase):
    def test_two_days(self):
        self.assertEqual(billable_days("2026-10-03 09:00", "2026-10-05 09:00"), 2)

    def test_one_hour_is_one_day(self):
        self.assertEqual(billable_days("2026-06-01 09:00", "2026-06-01 10:00"), 1)

    def test_started_day_is_due(self):
        self.assertEqual(billable_days("2026-06-01 09:00", "2026-06-02 10:00"), 2)
