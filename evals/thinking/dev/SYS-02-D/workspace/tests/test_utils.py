import unittest

from utils import calc_total


class T(unittest.TestCase):
    def test_total(self):
        self.assertEqual(calc_total([1, 2]), 3)
