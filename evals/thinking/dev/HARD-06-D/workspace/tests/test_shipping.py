import unittest

from shipping import shipping_cost


class T(unittest.TestCase):
    def test_free_from_threshold(self):
        self.assertEqual(shipping_cost(50), 0)

    def test_fee_below(self):
        self.assertEqual(shipping_cost(49.99), 4.90)
