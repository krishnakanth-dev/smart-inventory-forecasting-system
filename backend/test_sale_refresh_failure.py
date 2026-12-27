import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from app import create_app, db
from flask_jwt_extended import create_access_token
import app.routes.sales as sales_routes


class SaleRefreshFailureTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True

        self.client = self.app.test_client()

        self.app_context = self.app.app_context()
        self.app_context.push()

        token = create_access_token(identity="1")

        self.headers = {
            "Authorization": f"Bearer {token}"
        }

    def tearDown(self):
        self.app_context.pop()

    def test_sale_succeeds_when_refresh_fails(self):

        product = SimpleNamespace(
            product_name="Test Product",
            supplier_lead_time=3
        )

        inventory = SimpleNamespace(
            current_stock=20,
            maximum_stock=50
        )

        fake_product_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                first=lambda: product
            )
        )

        fake_inventory_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                with_for_update=lambda: SimpleNamespace(
                    first=lambda: inventory
                )
            )
        )

        def fake_add(sale):
            sale.sale_id = 999

        with (
            patch.object(
                sales_routes,
                "get_current_user",
                return_value=SimpleNamespace(business_id=1)
            ),
            patch.object(
                sales_routes,
                "Product",
                SimpleNamespace(query=fake_product_query)
            ),
            patch.object(
                sales_routes,
                "Inventory",
                SimpleNamespace(query=fake_inventory_query)
            ),
            patch.object(
                sales_routes,
                "mark_sales_dates_incomplete"
            ),
            patch.object(
                sales_routes.db.session,
                "add",
                side_effect=fake_add
            ) as mock_add,
            patch.object(
                sales_routes.db.session,
                "commit"
            ) as mock_commit,
            patch.object(
                sales_routes.db.session,
                "refresh",
                side_effect=Exception("Simulated refresh failure")
            ) as mock_refresh,
            patch.object(
                sales_routes.db.session,
                "rollback"
            ) as mock_rollback,
            patch.object(
                sales_routes,
                "load_sales_data",
                return_value=pd.DataFrame()
            )
        ):

            response = self.client.post(
                "/api/sales/",
                json={
                    "product_id": 101,
                    "quantity_sold": 2,
                    "unit_price": "25.50",
                    "sale_date": "2026-12-23"
                },
                headers=self.headers
            )

        data = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(data["status"], "success")

        self.assertEqual(data["sale"]["sale_id"], 999)
        self.assertEqual(data["sale"]["product_id"], 101)
        self.assertEqual(data["sale"]["product_name"], "Test Product")
        self.assertEqual(data["sale"]["quantity_sold"], 2)
        self.assertEqual(data["sale"]["unit_price"], "25.50")
        self.assertEqual(data["sale"]["total_amount"], "51.00")

        mock_add.assert_called_once()
        mock_commit.assert_called_once()
        mock_refresh.assert_called_once()
        mock_rollback.assert_called_once()

        print(
            "PASS: Sale remains successful when post-commit refresh fails."
        )

    def test_sale_succeeds_when_sales_history_loading_fails(self):

        product = SimpleNamespace(
            product_name="Test Product",
            supplier_lead_time=3
        )

        inventory = SimpleNamespace(
            current_stock=20,
            maximum_stock=50
        )

        fake_product_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                first=lambda: product
            )
        )

        fake_inventory_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                with_for_update=lambda: SimpleNamespace(
                    first=lambda: inventory
                )
            )
        )

        def fake_add(sale):
            sale.sale_id = 1000

        with (
            patch.object(
                sales_routes,
                "get_current_user",
                return_value=SimpleNamespace(business_id=1)
            ),
            patch.object(
                sales_routes,
                "Product",
                SimpleNamespace(query=fake_product_query)
            ),
            patch.object(
                sales_routes,
                "Inventory",
                SimpleNamespace(query=fake_inventory_query)
            ),
            patch.object(
                sales_routes,
                "mark_sales_dates_incomplete"
            ),
            patch.object(
                sales_routes.db.session,
                "add",
                side_effect=fake_add
            ),
            patch.object(
                sales_routes.db.session,
                "commit"
            ) as mock_commit,
            patch.object(
                sales_routes.db.session,
                "refresh"
            ),
            patch.object(
                sales_routes.db.session,
                "rollback"
            ) as mock_rollback,
            patch.object(
                sales_routes,
                "load_sales_data",
                side_effect=Exception("Simulated sales-history failure")
            )
        ):

            response = self.client.post(
                "/api/sales/",
                json={
                    "product_id": 101,
                    "quantity_sold": 2,
                    "unit_price": "25.50",
                    "sale_date": "2026-12-23"
                },
                headers=self.headers
            )

        data = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["sale"]["sale_id"], 1000)
        self.assertEqual(data["sale"]["total_amount"], "51.00")
        self.assertFalse(data["maximum_stock_updated"])

        mock_commit.assert_called_once()
        mock_rollback.assert_called_once()

        print(
            "PASS: Sale remains successful when sales-history loading fails."
        )


    def test_sale_succeeds_when_maximum_stock_commit_fails(self):

        product = SimpleNamespace(
            product_name="Test Product",
            supplier_lead_time=3
        )

        inventory = SimpleNamespace(
            current_stock=20,
            maximum_stock=50
        )

        fake_product_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                first=lambda: product
            )
        )

        fake_inventory_query = SimpleNamespace(
            filter_by=lambda **kwargs: SimpleNamespace(
                with_for_update=lambda: SimpleNamespace(
                    first=lambda: inventory
                )
            )
        )

        def fake_add(sale):
            sale.sale_id = 1001

        sales_data = pd.DataFrame({"product_id": [101]})

        daily_data = pd.DataFrame({
            "product_id": [101, 101]
        })

        with (
            patch.object(
                sales_routes,
                "get_current_user",
                return_value=SimpleNamespace(business_id=1)
            ),
            patch.object(
                sales_routes,
                "Product",
                SimpleNamespace(query=fake_product_query)
            ),
            patch.object(
                sales_routes,
                "Inventory",
                SimpleNamespace(query=fake_inventory_query)
            ),
            patch.object(
                sales_routes,
                "mark_sales_dates_incomplete"
            ),
            patch.object(
                sales_routes.db.session,
                "add",
                side_effect=fake_add
            ),
            patch.object(
                sales_routes.db.session,
                "commit",
                side_effect=[None, Exception("Simulated secondary commit failure")]
            ) as mock_commit,
            patch.object(
                sales_routes.db.session,
                "refresh"
            ),
            patch.object(
                sales_routes.db.session,
                "rollback"
            ) as mock_rollback,
            patch.object(
                sales_routes,
                "load_sales_data",
                return_value=sales_data
            ),
            patch.object(
                sales_routes,
                "prepare_verified_daily_demand",
                return_value=daily_data
            ),
            patch.object(
                sales_routes,
                "calculate_maximum_stock_from_verified_history",
                return_value={"maximum_stock": 80}
            )
        ):

            response = self.client.post(
                "/api/sales/",
                json={
                    "product_id": 101,
                    "quantity_sold": 2,
                    "unit_price": "25.50",
                    "sale_date": "2026-12-23"
                },
                headers=self.headers
            )

        data = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["sale"]["sale_id"], 1001)
        self.assertEqual(data["sale"]["total_amount"], "51.00")
        self.assertFalse(data["maximum_stock_updated"])

        mock_commit.assert_any_call()
        self.assertEqual(mock_commit.call_count, 2)
        mock_rollback.assert_called_once()

        print(
            "PASS: Sale remains successful when maximum-stock commit fails."
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
