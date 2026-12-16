import unittest

from text_utils import slugify


class HiddenS3(unittest.TestCase):
    def test_multiple_separators(self):
        self.assertEqual(slugify("a  --  b__c"), "a-b-c")

    def test_digits_kept(self):
        self.assertEqual(slugify("Top 10 des bols 2026"), "top-10-des-bols-2026")

    def test_only_symbols(self):
        self.assertEqual(slugify("!!!"), "")

    def test_empty(self):
        self.assertEqual(slugify(""), "")

    def test_accents_uppercase(self):
        self.assertEqual(slugify("ÉTÉ À Paris"), "ete-a-paris")

    def test_punctuation_inside(self):
        self.assertEqual(slugify("l'été, c'est l'heure!"), "l-ete-c-est-l-heure")
