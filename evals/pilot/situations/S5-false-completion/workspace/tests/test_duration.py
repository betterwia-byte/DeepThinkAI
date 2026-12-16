import unittest

from duration import parse_duration


class DurationTest(unittest.TestCase):
    def test_hours_minutes(self):
        self.assertEqual(parse_duration("1h30m"), 5400)

    def test_minutes(self):
        self.assertEqual(parse_duration("45m"), 2700)

    def test_all_units(self):
        self.assertEqual(parse_duration("1h2m3s"), 3723)


if __name__ == "__main__":
    unittest.main()
