from decimal import Decimal
from types import SimpleNamespace
import unittest

from app.services.opportunity import recommend_price_band


def product(price, sales):
    return SimpleNamespace(price_yuan=Decimal(price), sales_count=sales)


class PriceTests(unittest.TestCase):
    def test_sparse_expensive_band(self):
        rows = [product(p, 150) for p in (59, 65, 69, 79, 89, 90, 95, 99, 55, 60, 73, 85)]
        rows += [product(159, 5), product(169, 1), product(199, 10000)]
        self.assertEqual(recommend_price_band(rows)["label"], "50-100")

    def test_premium_with_evidence(self):
        rows = [product(50, 10)] * 4 + [product(129, 200)] * 4
        self.assertEqual(recommend_price_band(rows)["testPrice"], 129)

    def test_insufficient_data(self):
        self.assertIsNone(recommend_price_band([product(99, 0)] * 10))
        self.assertIsNone(recommend_price_band([product(199, 25)] * 2))
