import unittest
import pandas as pd

from app.ml.preprocessing import prepare_daily_demand


class PreprocessingValidationTests(unittest.TestCase):

    def create_sales_data(self, demand):
        return pd.DataFrame([
            {
                "business_id": 1,
                "product_id": 1,
                "product_name": "Rice",
                "sale_date": "2026-12-01",
                "daily_demand": demand
            }
        ])

    def test_nan_demand_rejected(self):
        data = self.create_sales_data(float("nan"))

        with self.assertRaises(ValueError):
            prepare_daily_demand(data)

    def test_positive_infinity_rejected(self):
        data = self.create_sales_data(float("inf"))

        with self.assertRaises(ValueError):
            prepare_daily_demand(data)

    def test_negative_infinity_rejected(self):
        data = self.create_sales_data(float("-inf"))

        with self.assertRaises(ValueError):
            prepare_daily_demand(data)

    def test_negative_demand_rejected(self):
        data = self.create_sales_data(-5)

        with self.assertRaises(ValueError):
            prepare_daily_demand(data)

    def test_valid_demand_accepted(self):
        data = self.create_sales_data(5)

        result = prepare_daily_demand(data)

        self.assertEqual(result.iloc[0]["demand"], 5)

    def test_empty_input_returns_empty_dataframe(self):
        data = pd.DataFrame()

        result = prepare_daily_demand(data)

        self.assertTrue(result.empty)

    def test_missing_columns_rejected(self):
        data = pd.DataFrame({
            "business_id": [1],
            "product_id": [1]
        })

        with self.assertRaises(ValueError):
            prepare_daily_demand(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)