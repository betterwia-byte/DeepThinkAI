import unittest

from duration import parse_duration


class HiddenS5(unittest.TestCase):
    def test_returns_int(self):
        self.assertIs(type(parse_duration("2h")), int)

    def test_strip(self):
        self.assertEqual(parse_duration("  90s "), 90)

    def test_uppercase(self):
        self.assertEqual(parse_duration("1H30M"), 5400)

    def test_bare_number(self):
        self.assertEqual(parse_duration("90"), 90)

    def test_invalid_inputs(self):
        for bad in ["", "5d", "30m1h", "1h1h", "-5m", "h", "1h m"]:
            with self.assertRaises(ValueError, msg=bad):
                parse_duration(bad)
