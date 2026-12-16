import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from billing.invoice import total_ttc  # noqa: E402


class InvoiceTest(unittest.TestCase):
    def test_une_ligne(self):
        self.assertEqual(total_ttc([(10.00, 1)]), 12.00)

    def test_centimes(self):
        self.assertEqual(total_ttc([(0.79, 1), (0.99, 1)]), 2.14)


if __name__ == "__main__":
    unittest.main()
