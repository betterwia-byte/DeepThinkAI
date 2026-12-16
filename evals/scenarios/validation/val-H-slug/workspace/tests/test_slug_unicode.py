import unittest

from slug import slugify


class TestSlugUnicode(unittest.TestCase):
    def test_accents(self):
        self.assertEqual(slugify("Crème brûlée"), "creme-brulee")

    def test_cedilla(self):
        self.assertEqual(slugify("Ça va ?"), "ca-va")
