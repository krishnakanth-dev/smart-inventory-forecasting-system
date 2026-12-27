import unittest
import numpy as np
import pandas as pd

from app.ml.dataset import FEATURE_COLUMNS, prepare_training_data
from app.ml.train import evaluate_models


class ModelEvaluationSafetyTests(unittest.TestCase):

    def create_synthetic_data(self):
        dates = pd.date_range(
            start="2026-01-01",
            periods=65,
            freq="D"
        )

        demand = np.array([
            10 + (i % 7) * 2 + (i % 5)
            for i in range(65)
        ], dtype=float)

        rows = []

        for i in range(14, 65):
            current_date = dates[i]
            past = demand[:i]

            month = current_date.month

            season = {
                1: 0, 2: 0, 11: 0, 12: 0,
                3: 1, 4: 1, 5: 1,
                6: 2, 7: 2, 8: 2, 9: 2,
                10: 3
            }[month]

            features = {
                "lag_1": past[-1],
                "lag_2": past[-2],
                "lag_3": past[-3],
                "lag_7": past[-7],
                "lag_14": past[-14],
                "rolling_mean_7": past[-7:].mean(),
                "rolling_mean_14": past[-14:].mean(),
                "day_of_week": current_date.day_of_week,
                "day_of_month": current_date.day,
                "month": month,
                "is_weekend": int(current_date.day_of_week >= 5),
                "season": season,
                "is_month_start": int(current_date.day <= 5)
            }

            rows.append({
                "business_id": 999,
                "product_id": 999,
                "product_name": "Synthetic Test Product",
                "date": current_date,
                "demand": demand[i],
                **features
            })

        return pd.DataFrame(rows)

    def test_dataset_preparation(self):
        featured_data = self.create_synthetic_data()

        datasets = prepare_training_data(
            featured_data,
            test_size=20
        )

        self.assertEqual(len(datasets), 1)

        dataset = datasets[0]

        self.assertEqual(
            list(dataset["X_train"].columns),
            FEATURE_COLUMNS
        )

        self.assertEqual(
            len(dataset["X_test"]),
            20
        )

        self.assertGreater(len(dataset["X_train"]), 0)

        print("PASS: Synthetic dataset prepared correctly.")

    def test_all_model_evaluation_methods(self):
        featured_data = self.create_synthetic_data()

        datasets = prepare_training_data(
            featured_data,
            test_size=20
        )

        results = evaluate_models(datasets[0])

        expected_models = {
            "Linear Regression",
            "Random Forest",
            "Gradient Boosting",
            "Moving Average"
        }

        self.assertEqual(
            set(results["model"]),
            expected_models
        )

        self.assertEqual(len(results), 4)

        self.assertTrue(
            np.isfinite(results[["MAE", "RMSE", "R2"]].values).all()
        )

        self.assertTrue(
            (results["MAE"] >= 0).all()
        )

        self.assertTrue(
            (results["RMSE"] >= 0).all()
        )

        self.assertTrue(
            results["MAE"].is_monotonic_increasing
        )

        print("\nMODEL EVALUATION RESULTS")
        print(results.to_string(index=False))
        print("\nPASS: All four evaluation methods completed.")

    def test_empty_dataset_rejected(self):
        with self.assertRaises(ValueError):
            prepare_training_data(pd.DataFrame())

        print("PASS: Empty dataset rejected.")

    def test_invalid_test_size_rejected(self):
        featured_data = self.create_synthetic_data()

        with self.assertRaises(ValueError):
            prepare_training_data(
                featured_data,
                test_size=0
            )

        print("PASS: Invalid test size rejected.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
