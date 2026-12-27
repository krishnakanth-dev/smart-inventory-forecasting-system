import unittest
from unittest.mock import patch, MagicMock
from sqlalchemy import text

import pandas as pd

from app import create_app, db
from app.ml import forecast_service
from app.ml.verified_data import prepare_verified_daily_demand
from app.ml.data_loader import load_sales_data


BUSINESS_ID = 120001

PRODUCTS = {
    1: "Rice",
    2: "Sugar",
    3: "Cooking Oil",
    4: "Milk",
    5: "Wheat Flour"
}


class RealModelForecastTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.app = create_app()
        cls.app_context = cls.app.app_context()
        cls.app_context.push()

        database = db.session.execute(
            text("SELECT DATABASE()")
        ).scalar()

        if database != "test":
            raise RuntimeError(
                f"Wrong database: {database}. Test cancelled."
            )

        print("\nConnected database:", database)

        sales_data = load_sales_data(BUSINESS_ID)

        cls.verified_data = prepare_verified_daily_demand(
            business_id=BUSINESS_ID,
            sales_data=sales_data
        )

    @classmethod
    def tearDownClass(cls):

        cls.app_context.pop()

    def test_all_five_real_models_generate_forecasts(self):

        for product_id, product_name in PRODUCTS.items():

            with self.subTest(product=product_name):

                product_history = self.verified_data[
                    self.verified_data["product_id"] == product_id
                ]

                self.assertGreaterEqual(
                    len(product_history),
                    15,
                    f"Insufficient verified history for {product_name}"
                )

                product = MagicMock()
                product.product_id = product_id
                product.business_id = BUSINESS_ID
                product.product_name = product_name

                with (
                    patch.object(
                        forecast_service.Product,
                        "query"
                    ) as product_query,
                    patch.object(
                        forecast_service,
                        "load_sales_data",
                        return_value=pd.DataFrame()
                    ),
                    patch.object(
                        forecast_service,
                        "prepare_verified_daily_demand",
                        return_value=product_history.copy()
                    ),
                    patch.object(
                        forecast_service,
                        "find_similar_products"
                    ) as similar_products
                ):

                    product_query.filter_by.return_value.first.return_value = product

                    predictions = forecast_service.generate_forecast(
                        business_id=BUSINESS_ID,
                        product_id=product_id,
                        forecast_days=7
                    )

                    similar_products.assert_not_called()

                self.assertEqual(len(predictions), 7)

                for prediction in predictions:

                    self.assertEqual(
                        prediction["data_source"],
                        "verified_ml"
                    )

                    self.assertGreaterEqual(
                        prediction["predicted_demand"],
                        0
                    )

                    self.assertTrue(
                        pd.notna(prediction["predicted_demand"])
                    )

                print(
                    f"PASS: {product_name} | "
                    f"7 predictions | "
                    f"Model: {predictions[0]['model_name']} | "
                    f"Demand: "
                    f"{[p['predicted_demand'] for p in predictions]}"
                )


if __name__ == "__main__":

    unittest.main(verbosity=2)
