import unittest

from slug import slugify


class Hidden(unittest.TestCase):
    def test_more(self):
        self.assertEqual(slugify("Öl & Wasser"), "ol-wasser")
        self.assertEqual(slugify("déjà-vu"), "deja-vu")
        self.assertEqual(slugify(""), "")
