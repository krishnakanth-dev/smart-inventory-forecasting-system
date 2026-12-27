import json
import os
import tempfile
import unittest

import pandas as pd
from unittest.mock import patch

from app.ml import model_manager
from app.ml.model_manager import (
    FEATURE_COLUMNS,
    train_and_save_models,
    load_saved_model
)


class FakeModel:

    def __init__(self):
        self.n_features_in_ = len(FEATURE_COLUMNS)
        self.feature_names_in_ = FEATURE_COLUMNS

    def fit(self, X, y):
        return self

    def predict(self, X):
        return [5.0] * len(X)

def fake_joblib_dump(model, path):
    with open(path, "wb") as file:
        file.write(b"test-model")


def create_dataset():

    return {
        "business_id": 5,
        "product_id": 21,
        "product_name": "Shirt A",
        "X_train": pd.DataFrame(
            [[1] * len(FEATURE_COLUMNS)],
            columns=FEATURE_COLUMNS
        ),
        "X_test": pd.DataFrame(
            [[2] * len(FEATURE_COLUMNS)],
            columns=FEATURE_COLUMNS
        ),
        "y_train": pd.Series([5.0]),
        "y_test": pd.Series([6.0])
    }



class ModelSelectionSafetyTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.model_dir = self.temp_dir.name

        self.dataset = create_dataset()

    def tearDown(self):

        self.temp_dir.cleanup()

    def run_selection_test(self, selected_method):

        results = pd.DataFrame([
            {
                "model": "Moving Average",
                "MAE": 1.0 if selected_method == "Moving Average" else 3.0,
                "RMSE": 1.5,
                "R2": 0.5
            },
            {
                "model": "Random Forest",
                "MAE": 1.0 if selected_method == "Random Forest" else 3.0,
                "RMSE": 1.4,
                "R2": 0.6
            }
        ])

        def fake_dump(model, path):
            with open(path, "wb") as file:
                file.write(b"test-model")

        with (
            patch.object(model_manager, "MODEL_DIR", self.model_dir),
            patch.object(model_manager, "evaluate_models", return_value=results),
            patch.object(model_manager, "get_model", return_value=FakeModel()),
            patch.object(
                model_manager.joblib,
                "dump",
                side_effect=fake_dump
            ),
            patch.object(
                model_manager.joblib,
                "load",
                return_value=FakeModel()
            )
        ):

            saved_results = train_and_save_models(
                [self.dataset],
                verified_data_pipeline=True
            )

            self.assertEqual(len(saved_results), 1)

            metadata_filename = "business_5_product_21.json"

            metadata_path = os.path.join(
                self.model_dir,
                metadata_filename
            )

            self.assertTrue(os.path.exists(metadata_path))

            with open(
                metadata_path,
                "r",
                encoding="utf-8"
            ) as file:
                stored_metadata = json.load(file)

            self.assertEqual(
                stored_metadata["model_name"],
                selected_method
            )

            if selected_method == "Moving Average":

                self.assertEqual(
                    stored_metadata["model_type"],
                    "baseline"
                )

                self.assertNotIn(
                    "model_filename",
                    stored_metadata
                )

                model, loaded_metadata = load_saved_model(5, 21)

                self.assertIsNone(model)

                self.assertEqual(
                    loaded_metadata["model_type"],
                    "baseline"
                )

                print(
                    "PASS: Moving Average baseline selected and loaded."
                )

            else:

                self.assertEqual(
                    stored_metadata["model_type"],
                    "ml"
                )

                model_filename = stored_metadata.get("model_filename")

                self.assertIsNotNone(model_filename)

                self.assertTrue(
                    model_filename.startswith(
                        "business_5_product_21_"
                    )
                )

                self.assertTrue(
                    model_filename.endswith(".joblib")
                )

                model_path = os.path.join(
                    self.model_dir,
                    model_filename
                )

                self.assertTrue(os.path.exists(model_path))

                model, loaded_metadata = load_saved_model(5, 21)

                self.assertIsNotNone(model)

                self.assertEqual(
                    loaded_metadata["model_filename"],
                    model_filename
                )

                self.assertEqual(
                    loaded_metadata["model_type"],
                    "ml"
                )

                print(
                    "PASS: Versioned Random Forest model selected and loaded."
                )
    def test_baseline_selection(self):

        self.run_selection_test("Moving Average")

    def test_ml_selection(self):

        self.run_selection_test("Random Forest")


    def test_successive_saves_create_unique_versions(self):

        model_path = os.path.join(
            self.model_dir,
            "business_5_product_21.joblib"
        )

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        with (
            patch.object(model_manager, "MODEL_DIR", self.model_dir),
            patch.object(
                model_manager.joblib,
                "dump",
                side_effect=fake_joblib_dump
            )
        ):

            first_metadata = {
                "business_id": 5,
                "product_id": 21,
                "model_name": "Random Forest",
                "model_type": "ml"
            }

            model_manager.save_model_artifacts(
                model_path,
                metadata_path,
                first_metadata,
                FakeModel()
            )

            first_filename = first_metadata["model_filename"]

            second_metadata = {
                "business_id": 5,
                "product_id": 21,
                "model_name": "Random Forest",
                "model_type": "ml"
            }

            model_manager.save_model_artifacts(
                model_path,
                metadata_path,
                second_metadata,
                FakeModel()
            )

            second_filename = second_metadata["model_filename"]

        self.assertNotEqual(first_filename, second_filename)

        self.assertTrue(
            os.path.exists(os.path.join(self.model_dir, first_filename))
        )

        self.assertTrue(
            os.path.exists(os.path.join(self.model_dir, second_filename))
        )

        with open(metadata_path, "r", encoding="utf-8") as file:
            active_metadata = json.load(file)

        self.assertEqual(
            active_metadata["model_filename"],
            second_filename
        )

        print(
            "PASS: Successive saves create unique versions and preserve the previous artifact."
        )
    def test_legacy_ml_metadata_without_model_type_loads(self):

        model_filename = "business_5_product_21.joblib"

        model_path = os.path.join(
            self.model_dir,
            model_filename
        )

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        # Simulate an older model artifact.
        with open(model_path, "wb") as file:
            file.write(b"legacy-model")

        # Older metadata did not contain model_type or model_filename.
        legacy_metadata = {
            "business_id": 5,
            "product_id": 21,
            "product_name": "Shirt A",
            "model_name": "Random Forest",
            "data_version": 3,
            "verified_data_pipeline": True,
            "features": FEATURE_COLUMNS
        }

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(legacy_metadata, file)

        with (
            patch.object(
                model_manager,
                "MODEL_DIR",
                self.model_dir
            ),
            patch.object(
                model_manager.joblib,
                "load",
                return_value=FakeModel()
            ) as mock_load
        ):

            model, loaded_metadata = load_saved_model(5, 21)

            self.assertIsNotNone(model)
            self.assertEqual(
                loaded_metadata["model_name"],
                "Random Forest"
            )

            self.assertNotIn(
                "model_type",
                loaded_metadata
            )

            mock_load.assert_called_once_with(model_path)

        print(
            "PASS: Legacy ML metadata without model_type loaded successfully."
        )

    def test_unsafe_model_filename_rejected(self):

        metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_name": "Random Forest",
            "model_type": "ml",
            "model_filename": "../outside.joblib",
            "data_version": 3,
            "verified_data_pipeline": True,
            "features": FEATURE_COLUMNS
        }

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        with open(metadata_path, "w", encoding="utf-8") as file:
            json.dump(metadata, file)

        with patch.object(
            model_manager,
            "MODEL_DIR",
            self.model_dir
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Invalid saved model filename"
            ):
                load_saved_model(5, 21)

        print("PASS: Unsafe model filename rejected.")

    def test_unverified_pipeline_rejected(self):




        with self.assertRaises(ValueError):

            train_and_save_models(
                [self.dataset],
                verified_data_pipeline=False
            )

        print(
            "PASS: Unverified training pipeline rejected."
        )

    def test_unsupported_model_name_rejected(self):

        results = pd.DataFrame([
            {
                "model": "Unknown Model",
                "MAE": 1.0,
                "RMSE": 1.5,
                "R2": 0.5
            }
        ])

        with (
            patch.object(model_manager, "MODEL_DIR", self.model_dir),
            patch.object(
                model_manager,
                "evaluate_models",
                return_value=results
            )
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Unsupported forecasting method"
            ):

                train_and_save_models(
                    [self.dataset],
                    verified_data_pipeline=True
                )

        print("PASS: Unsupported model name rejected.")

    def test_baseline_with_invalid_model_name_rejected(self):

        metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_name": "Random Forest",
            "model_type": "baseline",
            "data_version": 3,
            "verified_data_pipeline": True
        }

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(metadata, file)

        with patch.object(
            model_manager,
            "MODEL_DIR",
            self.model_dir
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Invalid baseline model metadata"
            ):

                load_saved_model(5, 21)

        print("PASS: Invalid baseline metadata rejected.")

    def test_ml_with_invalid_model_name_rejected(self):

        metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_name": "Moving Average",
            "model_type": "ml",
            "data_version": 3,
            "verified_data_pipeline": True
        }

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(metadata, file)

        with patch.object(
            model_manager,
            "MODEL_DIR",
            self.model_dir
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Invalid ML model metadata"
            ):

                load_saved_model(5, 21)

        print("PASS: Invalid ML metadata rejected.")
    def test_previous_model_preserved_when_metadata_save_fails(self):

        old_model_filename = "business_5_product_21_old.joblib"

        old_model_path = os.path.join(
            self.model_dir,
            old_model_filename
        )

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        original_metadata = {
            "business_id": 5,
            "product_id": 21,
            "model_name": "Random Forest",
            "model_type": "ml",
            "model_filename": old_model_filename,
            "data_version": 3,
            "verified_data_pipeline": True,
            "features": FEATURE_COLUMNS
        }

        with open(old_model_path, "wb") as file:
            file.write(b"original-model")

        with open(metadata_path, "w", encoding="utf-8") as file:
            json.dump(original_metadata, file)

        original_replace = os.replace

        def fail_metadata_replace(source, destination):

            if destination == metadata_path:
                raise OSError(
                    "Simulated metadata replacement failure"
                )

            return original_replace(source, destination)

        with (
            patch.object(model_manager, "MODEL_DIR", self.model_dir),
            patch.object(
                model_manager.joblib,
                "dump",
                side_effect=fake_joblib_dump
            ),
            patch(
                "app.ml.model_manager.os.replace",
                side_effect=fail_metadata_replace
            )
        ):

            with self.assertRaisesRegex(
                OSError,
                "Simulated metadata replacement failure"
            ):

                model_manager.save_model_artifacts(
                    model_path=os.path.join(
                        self.model_dir,
                        "business_5_product_21.joblib"
                    ),
                    metadata_path=metadata_path,
                    metadata={
                        "business_id": 5,
                        "product_id": 21,
                        "model_name": "Random Forest",
                        "model_type": "ml"
                    },
                    model=FakeModel()
                )

        with open(old_model_path, "rb") as file:
            self.assertEqual(file.read(), b"original-model")

        with open(metadata_path, "r", encoding="utf-8") as file:
            self.assertEqual(json.load(file), original_metadata)

        remaining_models = [
            filename
            for filename in os.listdir(self.model_dir)
            if filename.endswith(".joblib")
        ]

        self.assertEqual(
            remaining_models,
            [old_model_filename]
        )

        print(
            "PASS: Previous model and metadata preserved after activation failure."
        )

    def test_new_model_removed_when_metadata_save_fails(self):

        metadata_path = os.path.join(
            self.model_dir,
            "business_5_product_21.json"
        )

        original_replace = os.replace

        def fail_metadata_replace(source, destination):

            if destination == metadata_path:
                raise OSError(
                    "Simulated metadata replacement failure"
                )

            return original_replace(source, destination)

        with (
            patch.object(model_manager, "MODEL_DIR", self.model_dir),
            patch.object(
                model_manager.joblib,
                "dump",
                side_effect=fake_joblib_dump
            ),
            patch(
                "app.ml.model_manager.os.replace",
                side_effect=fail_metadata_replace
            )
        ):

            with self.assertRaisesRegex(
                OSError,
                "Simulated metadata replacement failure"
            ):

                model_manager.save_model_artifacts(
                    model_path=os.path.join(
                        self.model_dir,
                        "business_5_product_21.joblib"
                    ),
                    metadata_path=metadata_path,
                    metadata={
                        "business_id": 5,
                        "product_id": 21,
                        "model_name": "Random Forest",
                        "model_type": "ml"
                    },
                    model=FakeModel()
                )

        self.assertFalse(os.path.exists(metadata_path))

        remaining_models = [
            filename
            for filename in os.listdir(self.model_dir)
            if filename.endswith(".joblib")
        ]

        self.assertEqual(remaining_models, [])

        print(
            "PASS: New model artifact removed after activation failure."
        )
if __name__ == "__main__":

    unittest.main(verbosity=2)
