import unittest
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

import pandas as pd

from app import create_app
from app.ml import forecast_service

class FakeModel:

    def predict(self, X):
        # Return the latest lag_1 value.
        return [float(X.iloc[0]["lag_1"])]


def create_verified_history():

    start_date = date(2026, 12, 1)

    rows = []

    for day in range(20):

        rows.append({
            "product_id": 21,
            "date": start_date + timedelta(days=day),
            "demand": float(day + 1)
        })

    return pd.DataFrame(rows)


class ForecastServiceSafetyTests(unittest.TestCase):

    def setUp(self):

        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()

        self.product = MagicMock()
        self.product.product_id = 21
        self.product.business_id = 5
        self.product.product_name = "Shirt A"

        self.history = create_verified_history()

    def tearDown(self):

        self.app_context.pop()
    def run_forecast(self, model_type, model_name):

        metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_type": model_type,
            "model_name": model_name
        }

        model = (
            None
            if model_type == "baseline"
            else FakeModel()
        )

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
                return_value=self.history.copy()
            ),
            patch.object(
                forecast_service,
                "load_saved_model",
                return_value=(model, metadata)
            ),
            patch.object(
                forecast_service,
                "find_similar_products"
            ) as similar_products
        ):

            product_query.filter_by.return_value.first.return_value = self.product

            predictions = forecast_service.generate_forecast(
                business_id=5,
                product_id=21,
                forecast_days=7
            )

            # Verify similar-product fallback was not used.
            similar_products.assert_not_called()

        return predictions

    def test_baseline_forecasting(self):

        predictions = self.run_forecast(
            "baseline",
            "Moving Average"
        )

        self.assertEqual(len(predictions), 7)

        # First prediction: average of 14 through 20.
        self.assertEqual(
            predictions[0]["predicted_demand"],
            17.0
        )

        # Recursive Moving Average remains 17.
        self.assertEqual(
            predictions[1]["predicted_demand"],
            17.43
        )

        for prediction in predictions:

            self.assertEqual(
                prediction["data_source"],
                "verified_baseline"
            )

            self.assertGreaterEqual(
                prediction["predicted_demand"],
                0
            )

        print("PASS: Moving Average forecasting verified.")

    def test_ml_forecasting(self):

        predictions = self.run_forecast(
            "ml",
            "Random Forest"
        )

        self.assertEqual(len(predictions), 7)

        # FakeModel predicts lag_1 recursively.
        self.assertEqual(
            predictions[0]["predicted_demand"],
            20.0
        )

        self.assertEqual(
            predictions[1]["predicted_demand"],
            20.0
        )

        for prediction in predictions:

            self.assertEqual(
                prediction["data_source"],
                "verified_ml"
            )

            self.assertGreaterEqual(
                prediction["predicted_demand"],
                0
            )

        print("PASS: ML forecasting verified.")

    def test_negative_ml_predictions_clipped(self):

        metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_type": "ml",
            "model_name": "Random Forest"
        }

        negative_model = MagicMock()

        negative_model.predict.return_value = [-10.0]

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
                return_value=self.history.copy()
            ),
            patch.object(
                forecast_service,
                "load_saved_model",
                return_value=(negative_model, metadata)
            )
        ):

            product_query.filter_by.return_value.first.return_value = self.product

            predictions = forecast_service.generate_forecast(
                5,
                21,
                7
            )

        self.assertTrue(
            all(
                prediction["predicted_demand"] == 0
                for prediction in predictions
            )
        )

        print("PASS: Negative predictions clipped to zero.")

    def test_missing_model_uses_fallback(self):

        similar_product = MagicMock()

        similar_product.product_id = 22

        estimate = {
            "method": "Similar Product Average",
            "average_daily_demand": 4.5
        }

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
                return_value=self.history.copy()
            ),
            patch.object(
                forecast_service,
                "load_saved_model",
                side_effect=FileNotFoundError()
            ),
            patch.object(
                forecast_service,
                "find_similar_products",
                return_value=[similar_product]
            ),
            patch.object(
                forecast_service,
                "load_similar_products_sales",
                return_value=pd.DataFrame()
            ),
            patch.object(
                forecast_service,
                "estimate_demand_from_similar_products",
                return_value=estimate
            )
        ):

            product_query.filter_by.return_value.first.return_value = self.product

            predictions = forecast_service.generate_forecast(
                5,
                21,
                7
            )

        self.assertEqual(len(predictions), 7)

        for prediction in predictions:

            self.assertEqual(
                prediction["data_source"],
                "verified_similar_products"
            )

            self.assertEqual(
                prediction["predicted_demand"],
                4.5
            )

        print("PASS: Missing-model fallback verified.")

    def test_invalid_forecast_period(self):

        with self.assertRaises(ValueError):

            forecast_service.generate_forecast(
                5,
                21,
                10
            )

        print("PASS: Invalid forecast period rejected.")


if __name__ == "__main__":

    unittest.main(verbosity=2)