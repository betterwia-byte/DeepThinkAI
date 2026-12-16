import unittest

from tags import unique_tags


class T(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(unique_tags(['rouge', 'vert', 'rouge', 'bleu']), ['rouge', 'vert', 'bleu'])
