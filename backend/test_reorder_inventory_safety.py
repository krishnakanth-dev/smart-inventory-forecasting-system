from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from app import create_app
from app.services import reorder_service


app = create_app()

with app.app_context():

    # Simulated product and inventory
    product = SimpleNamespace(
        product_id=999,
        product_name="Safety Test Product",
        supplier_lead_time=2
    )

    inventory = SimpleNamespace(
        current_stock=20,
        minimum_stock=5,
        maximum_stock=50
    )

    original_current_stock = inventory.current_stock
    original_maximum_stock = inventory.maximum_stock

    # Simulated forecasts for the next two days
    tomorrow = date.today() + timedelta(days=1)

    forecasts = [
        SimpleNamespace(
            forecast_date=tomorrow,
            predicted_demand=10
        ),
        SimpleNamespace(
            forecast_date=tomorrow + timedelta(days=1),
            predicted_demand=12
        )
    ]

    # Mock query objects
    class MockProductQuery:
        def filter_by(self, **kwargs):
            return self

        def first(self):
            return product

    class MockInventoryQuery:
        def filter_by(self, **kwargs):
            return self

        def first(self):
            return inventory

    class MockForecastQuery:
        def filter(self, *args, **kwargs):
            return self

        def order_by(self, *args, **kwargs):
            return self

        def all(self):
            return forecasts

    # Simulated historical sales
    sales_data = pd.DataFrame({
        "product_id": [999, 999],
        "sale_date": [date.today(), date.today()],
        "daily_demand": [5, 8]
    })

    # Controlled maximum stock calculation
    maximum_stock_data = {
        "maximum_stock": 100,
        "demand_std": 2.0
    }

    print("\nREORDER INVENTORY SAFETY TEST")
    print("=" * 55)

    with (
        patch.object(reorder_service.Product, "query", MockProductQuery()),
        patch.object(reorder_service.Inventory, "query", MockInventoryQuery()),
        patch.object(reorder_service.Forecast, "query", MockForecastQuery()),
        patch.object(reorder_service, "load_sales_data", return_value=sales_data),
        patch.object(
            reorder_service,
            "prepare_verified_daily_demand",
            return_value=pd.DataFrame({
                "business_id": [5, 5],
                "product_id": [999, 999],
                "product_name": ["Safety Test Product", "Safety Test Product"],
                "date": [date.today() - timedelta(days=1), date.today()],
                "demand": [5, 8]
            })
        ),
        patch.object(
            reorder_service,
            "calculate_maximum_stock_from_verified_history",
            return_value=maximum_stock_data
        )
    ):

        result = reorder_service.calculate_reorder_recommendation(
            business_id=5,
            product_id=999
        )

    # Verify inventory was not modified
    assert inventory.current_stock == original_current_stock, (
        "FAIL: Current stock was modified!"
    )

    assert inventory.maximum_stock == original_maximum_stock, (
        "FAIL: Maximum stock was modified!"
    )

    # Verify the calculated recommendation
    assert result["maximum_stock"] == 100, (
        "FAIL: Calculated maximum stock was not returned."
    )

    print("PASS: Reorder calculation completed.")
    print(f"Original current stock: {original_current_stock}")
    print(f"Current stock after calculation: {inventory.current_stock}")
    print(f"Original maximum stock: {original_maximum_stock}")
    print(f"Maximum stock after calculation: {inventory.maximum_stock}")
    print(f"Calculated maximum stock in recommendation: {result['maximum_stock']}")

    print("\nSUCCESS: Inventory remained unchanged.")
