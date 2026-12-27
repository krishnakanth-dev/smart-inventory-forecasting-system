import unittest
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from app import create_app
from app.services import reorder_service

class ReorderLowStockTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        self.app_context.pop()
    def test_low_stock_recommendation_without_database_writes(self):

        # Simulated Fresh Mart Demo product
        product = SimpleNamespace(
            product_id=21,
            business_id=5,
            product_name="Shirt A",
            supplier_lead_time=2
        )

        # Simulated inventory (no actual database record modified)
        inventory = SimpleNamespace(
            current_stock=3,
            minimum_stock=1,
            maximum_stock=50
        )

        # Simulated forecasts for the next two days
        today = date.today()

        forecast_records = [
            SimpleNamespace(
                forecast_date=today + timedelta(days=1),
                predicted_demand=5,
                generated_at=None,
                forecast_id=1
            ),
            SimpleNamespace(
                forecast_date=today + timedelta(days=2),
                predicted_demand=6,
                generated_at=None,
                forecast_id=2
            )
        ]

        # Simulated historical sales
        sales_data = pd.DataFrame({
            "product_id": [21, 21],
            "sale_date": [today - timedelta(days=1), today - timedelta(days=2)],
            "daily_demand": [5, 4]
        })

        daily_data = pd.DataFrame({
            "product_id": [21, 21],
            "date": [today, today - timedelta(days=1)],
            "demand": [5, 4]
        })

        # Simulated maximum stock calculation
        maximum_stock_data = {
            "maximum_stock": 50,
            "demand_std": 2.0
        }

        original_stock = inventory.current_stock
        original_maximum_stock = inventory.maximum_stock

        with (
            patch.object(reorder_service.Product, "query") as product_query,
            patch.object(reorder_service.Inventory, "query") as inventory_query,
            patch.object(reorder_service.Forecast, "query") as forecast_query,
            patch.object(
                reorder_service,
                "load_sales_data",
                return_value=sales_data
            ),
            patch.object(
                reorder_service,
                "prepare_verified_daily_demand",
                return_value=daily_data
            ),
            patch.object(
                reorder_service,
                "calculate_maximum_stock_from_verified_history",
                return_value=maximum_stock_data
            )
        ):

            product_query.filter_by.return_value.first.return_value = product

            inventory_query.filter_by.return_value.first.return_value = inventory

            forecast_query.filter.return_value.order_by.return_value.all.return_value = (
                forecast_records
            )

            result = reorder_service.calculate_reorder_recommendation(
                business_id=5,
                product_id=21
            )

        print("\nLOW STOCK REORDER TEST")
        print("=" * 45)

        print("Product:", result["product_name"])
        print("Business ID:", result["business_id"])
        print("Product ID:", result["product_id"])
        print("Simulated stock:", result["current_stock"])
        print("Predicted demand:", result["predicted_demand"])
        print("Reorder point:", result["reorder_point"])
        print("Recommended quantity:", result["recommended_quantity"])

        self.assertEqual(result["business_id"], 5)
        self.assertEqual(result["product_id"], 21)
        self.assertEqual(result["product_name"], "Shirt A")

        self.assertGreater(result["recommended_quantity"], 0)

        # Verify inventory was not modified
        self.assertEqual(inventory.current_stock, original_stock)
        self.assertEqual(
            inventory.maximum_stock,
            original_maximum_stock
        )

        print("\nINVENTORY SAFETY")
        print("Original stock:", original_stock)
        print("Stock after calculation:", inventory.current_stock)
        print("Original maximum stock:", original_maximum_stock)
        print("Maximum stock after calculation:", inventory.maximum_stock)

        print("\nSUCCESS: Recommendation calculated without database writes.")

if __name__ == "__main__":
    unittest.main(verbosity=2)