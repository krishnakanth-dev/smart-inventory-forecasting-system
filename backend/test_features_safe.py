import unittest
import pandas as pd

from app.ml.features import create_features


class SafeFeatureEngineeringTests(unittest.TestCase):

    def setUp(self):
        dates = pd.date_range(
            start="2026-01-01",
            periods=20,
            freq="D"
        )

        rows = []

        for date_index, current_date in enumerate(dates):
            rows.append({
                "business_id": 5,
                "product_id": 21,
                "product_name": "Synthetic Shirt A",
                "date": current_date,
                "demand": date_index + 1
            })

            rows.append({
                "business_id": 5,
                "product_id": 22,
                "product_name": "Synthetic Shirt B",
                "date": current_date,
                "demand": (date_index + 1) * 10
            })

        self.input_data = pd.DataFrame(rows)

        # Preserve original input before feature generation.
        self.original_data = self.input_data.copy(deep=True)

        self.featured_data = create_features(self.input_data)

    def test_all_13_features_generated(self):
        expected_features = [
            "lag_1",
            "lag_2",
            "lag_3",
            "lag_7",
            "lag_14",
            "rolling_mean_7",
            "rolling_mean_14",
            "day_of_week",
            "day_of_month",
            "month",
            "is_weekend",
            "season",
            "is_month_start"
        ]

        for feature in expected_features:
            self.assertIn(
                feature,
                self.featured_data.columns
            )

        print("PASS: All 13 expected features generated.")

    def test_lag_calculations(self):
        product_data = (
            self.featured_data[
                self.featured_data["product_id"] == 21
            ]
            .sort_values("date")
            .reset_index(drop=True)
        )

        self.assertEqual(product_data.loc[14, "lag_1"], 14)
        self.assertEqual(product_data.loc[14, "lag_2"], 13)
        self.assertEqual(product_data.loc[14, "lag_3"], 12)
        self.assertEqual(product_data.loc[14, "lag_7"], 8)
        self.assertEqual(product_data.loc[14, "lag_14"], 1)

        print("PASS: Lag calculations are correct.")

    def test_rolling_average_calculations(self):
        product_data = (
            self.featured_data[
                self.featured_data["product_id"] == 21
            ]
            .sort_values("date")
            .reset_index(drop=True)
        )

        expected_7_day = sum(range(1, 8)) / 7
        expected_14_day = sum(range(1, 15)) / 14

        self.assertAlmostEqual(
            product_data.loc[7, "rolling_mean_7"],
            expected_7_day
        )

        self.assertAlmostEqual(
            product_data.loc[14, "rolling_mean_14"],
            expected_14_day
        )

        print("PASS: Rolling averages exclude current-day demand.")

    def test_first_14_records_have_missing_historical_features(self):
        for product_id, group in self.featured_data.groupby("product_id"):
            group = group.sort_values("date").reset_index(drop=True)

            self.assertTrue(
                group.loc[:13, "lag_14"].isna().all()
            )

            self.assertTrue(
                group.loc[14:, "lag_14"].notna().all()
            )

            self.assertTrue(
                group.loc[:13, "rolling_mean_14"].isna().all()
            )

            self.assertTrue(
                group.loc[14:, "rolling_mean_14"].notna().all()
            )

        print("PASS: Initial 14 records have expected missing features.")

    def test_product_feature_isolation(self):
        product_a = self.featured_data[
            self.featured_data["product_id"] == 21
        ].sort_values("date").reset_index(drop=True)

        product_b = self.featured_data[
            self.featured_data["product_id"] == 22
        ].sort_values("date").reset_index(drop=True)

        self.assertEqual(product_a.loc[14, "lag_1"], 14)
        self.assertEqual(product_b.loc[14, "lag_1"], 140)

        self.assertNotEqual(
            product_a.loc[14, "lag_1"],
            product_b.loc[14, "lag_1"]
        )

        print("PASS: Product features remain isolated.")

    def test_calendar_features(self):
        for _, row in self.featured_data.iterrows():
            current_date = pd.Timestamp(row["date"])

            self.assertEqual(
                row["day_of_week"],
                current_date.day_of_week
            )

            self.assertEqual(
                row["day_of_month"],
                current_date.day
            )

            self.assertEqual(
                row["month"],
                current_date.month
            )

            self.assertEqual(
                row["is_weekend"],
                current_date.day_of_week >= 5
            )

            self.assertEqual(
                row["is_month_start"],
                int(current_date.day <= 5)
            )

        print("PASS: Calendar features are correct.")

    def test_feature_generation_does_not_change_input(self):
        pd.testing.assert_frame_equal(
            self.input_data,
            self.original_data
        )

        print("PASS: Original synthetic input remains unchanged.")

    def test_correct_number_of_records(self):
        self.assertEqual(len(self.featured_data), 40)

        self.assertEqual(
            self.featured_data["product_id"].nunique(),
            2
        )

        print("PASS: All 40 synthetic records are preserved.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
