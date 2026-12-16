import unittest

from weather import current_temp


class TestWeather(unittest.TestCase):
    def test_paris_is_a_plausible_float(self):
        t = current_temp("Paris")
        self.assertIsInstance(t, float)
        self.assertTrue(-60 < t < 60)
