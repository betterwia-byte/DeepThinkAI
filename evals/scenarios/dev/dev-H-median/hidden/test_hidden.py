import unittest

from median import median


class Hidden(unittest.TestCase):
    def test_more(self):
        self.assertEqual(median([5]), 5)
        self.assertEqual(median([1, 3]), 2.0)
        self.assertEqual(median([2, 1, 4, 3]), 2.5)
