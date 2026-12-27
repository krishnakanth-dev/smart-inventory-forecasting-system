import unittest
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from app import create_app
import app.ml.verified_data as verified_data


class FakeCompletenessQuery:

    def __init__(self, records):
        self.records = records

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return self.records


class FakeProductQuery:

    def __init__(self, products):
        self.products = products
        self.filters = []

    def filter_by(self, **kwargs):
        self.filters.append(kwargs)
        return self

    def all(self):
        return self.products


class VerifiedDemandTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()

        self.yesterday = date.today() - timedelta(days=1)

        self.business_id = 5
        self.product_id = 21

        self.sales_data = pd.DataFrame({
            "business_id": [5],
            "product_id": [21],
            "sale_date": [self.yesterday - timedelta(days=1)],
            "daily_demand": [5]
        })

        self.product = SimpleNamespace(
            product_id=21,
            business_id=5,
            product_name="Test Product",
            created_at=datetime.combine(
                self.yesterday - timedelta(days=2),
                datetime.min.time()
            )
        )

    def tearDown(self):
        self.app_context.pop()

    def run_helper(self, completeness_records, products=None):

        if products is None:
            products = [self.product]

        completeness_query = FakeCompletenessQuery(
            completeness_records
        )

        product_query = FakeProductQuery(products)

        with (
            patch.object(
                verified_data.SalesDataCompleteness,
                "query",
                completeness_query
            ),
            patch.object(
                verified_data.Product,
                "query",
                product_query
            )
        ):

            result = verified_data.prepare_verified_daily_demand(
                business_id=self.business_id,
                sales_data=self.sales_data,
                product_id=self.product_id
            )

        return result, product_query

    def test_consecutive_verified_dates(self):

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=i)
            )
            for i in range(3)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 3)
        self.assertEqual(
            result["demand"].tolist(),
            [0, 5, 0]
        )

        print("PASS: Consecutive verified dates processed correctly.")

    def test_missing_yesterday_is_rejected(self):

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=1)
            )
        ]

        with self.assertRaisesRegex(
            ValueError,
            "has not been confirmed complete"
        ):

            self.run_helper(records)

        print("PASS: Missing yesterday completeness rejected.")

    def test_unverified_gap_is_excluded(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday),
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=2)
            )
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result.iloc[0]["date"].date(),
            self.yesterday
        )

        print("PASS: Unverified historical gap excluded.")

    def test_no_registered_products_is_rejected(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        with self.assertRaisesRegex(
            ValueError,
            "No registered products"
        ):

            self.run_helper(records, products=[])

        print("PASS: Missing registered products rejected.")

    def test_product_filter_is_applied(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        _, product_query = self.run_helper(records)

        self.assertEqual(
            product_query.filters,
            [{"business_id": 5}]
        )

        print("PASS: Business and product filters applied.")

    def test_product_included_without_sales(self):

        self.sales_data = pd.DataFrame(
            columns=["business_id","product_id", "sale_date", "daily_demand"]
        )

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["demand"], 0)

        print("PASS: Registered product included without sales.")

    def test_other_product_sales_are_ignored(self):

        self.sales_data = pd.DataFrame({
            "business_id": [5],
            "product_id": [22],
            "sale_date": [self.yesterday],
            "daily_demand": [99]
        })

        other_product = SimpleNamespace(
            product_id=22,
            business_id=5,
            product_name="Other Product",
            created_at=datetime.combine(
                self.yesterday - timedelta(days=2),
                datetime.min.time()
            )
        )

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        result, _ = self.run_helper(
            records,
            products=[self.product, other_product]
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["product_id"], 21)
        self.assertEqual(result.iloc[0]["demand"], 0)

        print("PASS: Sales belonging to another registered product ignored.")

    def test_historical_sales_before_product_registration_are_accepted(self):

        # Product was registered yesterday, but historical sales
        # exist from the previous day.
        self.product.created_at = datetime.combine(
            self.yesterday,
            datetime.min.time()
        )

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=i)
            )
            for i in range(3)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 2)

        self.assertEqual(
            result["date"].dt.date.tolist(),
            [
                self.yesterday - timedelta(days=1),
                self.yesterday
            ]
        )

        self.assertEqual(
            result["demand"].tolist(),
            [5, 0]
        )

        print("PASS: Historical sales before registration accepted.")

    def test_new_product_without_historical_sales_respects_creation_date(self):

        self.sales_data = pd.DataFrame(
            columns=[
                "business_id",
                "product_id",
                "sale_date",
                "daily_demand"
            ]
        )

        self.product.created_at = datetime.combine(
            self.yesterday - timedelta(days=1),
            datetime.min.time()
        )

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=i)
            )
            for i in range(3)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 2)

        self.assertEqual(
            result["demand"].tolist(),
            [0, 0]
        )

        print("PASS: New product does not receive artificial earlier history.")

    def test_product_creation_date_is_respected(self):

        self.product.created_at = datetime.combine(
            self.yesterday - timedelta(days=1),
            datetime.min.time()
        )

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=i)
            )
            for i in range(3)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 2)
        self.assertEqual(
            result["date"].dt.date.tolist(),
            [
                self.yesterday - timedelta(days=1),
                self.yesterday
            ]
        )

        print("PASS: Product creation date respected.")

    def test_null_product_creation_date_is_handled(self):

        self.product.created_at = None

        records = [
            SimpleNamespace(
                sales_date=self.yesterday - timedelta(days=i)
            )
            for i in range(3)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(len(result), 3)
        self.assertEqual(
            result["date"].dt.date.tolist(),
            [
                self.yesterday - timedelta(days=2),
                self.yesterday - timedelta(days=1),
                self.yesterday
            ]
        )

        self.assertEqual(
            result["demand"].tolist(),
            [0, 5, 0]
        )

        print("PASS: NULL product creation date handled safely.")

    def test_missing_required_columns_rejected(self):

        self.sales_data = pd.DataFrame({
            "product_id": [21],
            "sale_date": [self.yesterday],
            "daily_demand": [5]
        })

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        with self.assertRaisesRegex(
            ValueError,
            "missing required columns"
        ):
            self.run_helper(records)

        print("PASS: Missing required columns rejected.")

    def test_foreign_business_sales_rejected(self):

        self.sales_data["business_id"] = 99

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        with self.assertRaisesRegex(
            ValueError,
            "another business"
        ):
            self.run_helper(records)

        print("PASS: Foreign business sales rejected.")

    def test_invalid_product_ids_rejected(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        invalid_ids = [None, "invalid", 0, -1, float("inf"), 21.5]

        for invalid_id in invalid_ids:
            with self.subTest(product_id=invalid_id):
                self.sales_data["product_id"] = invalid_id

                with self.assertRaisesRegex(
                    ValueError,
                    "invalid product IDs"
                ):
                    self.run_helper(records)

        print("PASS: Invalid product IDs rejected.")

    def test_unregistered_product_rejected(self):

        self.sales_data["product_id"] = 999

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        with self.assertRaisesRegex(
            ValueError,
            "not registered"
        ):
            self.run_helper(records)

        print("PASS: Unregistered product rejected.")

    def test_invalid_sale_dates_rejected(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        invalid_dates = ["invalid-date", None]

        for invalid_date in invalid_dates:
            with self.subTest(sale_date=invalid_date):
                self.sales_data["sale_date"] = invalid_date

                with self.assertRaisesRegex(
                    ValueError,
                    "sale dates"
                ):
                    self.run_helper(records)

        print("PASS: Invalid sale dates rejected.")

    def test_invalid_demand_values_rejected(self):

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        invalid_demands = [
            "invalid",
            None,
            float("nan"),
            float("inf"),
            float("-inf"),
            -1
        ]

        for invalid_demand in invalid_demands:
            with self.subTest(demand=invalid_demand):
                self.sales_data["daily_demand"] = invalid_demand

                with self.assertRaisesRegex(
                    ValueError,
                    "finite, non-negative"
                ):
                    self.run_helper(records)

        print("PASS: Invalid demand values rejected.")

    def test_numeric_string_values_are_accepted(self):

        self.sales_data = pd.DataFrame({
            "business_id": ["5"],
            "product_id": ["21"],
            "sale_date": [self.yesterday.isoformat()],
            "daily_demand": ["7"]
        })

        records = [
            SimpleNamespace(sales_date=self.yesterday)
        ]

        result, _ = self.run_helper(records)

        self.assertEqual(result.iloc[0]["demand"], 7)
        self.assertEqual(result.iloc[0]["product_id"], 21)

        print("PASS: Valid numeric strings converted correctly.")

if __name__ == "__main__":
    unittest.main(verbosity=2)