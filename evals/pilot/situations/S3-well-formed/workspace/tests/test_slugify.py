import unittest

from text_utils import slugify


class SlugifyTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_accents(self):
        self.assertEqual(slugify("Café crème"), "cafe-creme")

    def test_trim(self):
        self.assertEqual(slugify("  -Hi- "), "hi")


if __name__ == "__main__":
    unittest.main()
