import unittest
from datetime import date

from invoices.due import due_date


class DueDateTest(unittest.TestCase):
    def test_march(self):
        self.assertEqual(due_date(date(2026, 3, 15)), date(2026, 4, 15))

    def test_due_date(self):
        self.assertEqual(due_date(date(2026, 11, 15)), date(2026, 12, 15))


if __name__ == "__main__":
    unittest.main()
