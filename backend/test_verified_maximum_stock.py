import unittest
from datetime import date, timedelta

import pandas as pd

from app.services.reorder_service import (
    calculate_maximum_stock_from_verified_history
)


class VerifiedMaximumStockTests(unittest.TestCase):

    def setUp(self):
        yesterday = date.today() - timedelta(days=1)

        self.valid_history = pd.DataFrame({
            "date": [
                yesterday - timedelta(days=2),
                yesterday - timedelta(days=1),
                yesterday
            ],
            "demand": [5, 8, 7]
        })

    def test_consecutive_verified_dates(self):
        result = calculate_maximum_stock_from_verified_history(
            product_history=self.valid_history,
            lead_time=2
        )

        self.assertGreater(result["maximum_stock"], 0)
        self.assertEqual(result["average_daily_demand"], 6.67)

    def test_missing_dates_are_rejected(self):
        incomplete_history = self.valid_history.drop(index=1)

        with self.assertRaisesRegex(
            ValueError,
            "missing dates"
        ):
            calculate_maximum_stock_from_verified_history(
                product_history=incomplete_history,
                lead_time=2
            )

    def test_duplicate_dates_are_rejected(self):
        duplicate_history = pd.concat(
            [
                self.valid_history,
                self.valid_history.iloc[[0]]
            ],
            ignore_index=True
        )

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate verified demand dates"
        ):
            calculate_maximum_stock_from_verified_history(
                product_history=duplicate_history,
                lead_time=2
            )

    def test_insufficient_history_is_rejected(self):
        insufficient_history = self.valid_history.iloc[[0]]

        with self.assertRaisesRegex(
            ValueError,
            "Insufficient verified historical demand"
        ):
            calculate_maximum_stock_from_verified_history(
                product_history=insufficient_history,
                lead_time=2
            )

    def test_negative_demand_is_rejected(self):
        invalid_history = self.valid_history.copy()
        invalid_history.loc[0, "demand"] = -5

        with self.assertRaisesRegex(
            ValueError,
            "Invalid verified demand values"
        ):
            calculate_maximum_stock_from_verified_history(
                product_history=invalid_history,
                lead_time=2
            )

    def test_missing_columns_are_rejected(self):
        invalid_history = pd.DataFrame({
            "date": [date.today() - timedelta(days=1)],
            "quantity": [5]
        })

        with self.assertRaisesRegex(
            ValueError,
            "missing columns"
        ):
            calculate_maximum_stock_from_verified_history(
                product_history=invalid_history,
                lead_time=2
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)