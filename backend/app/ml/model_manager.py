import os
import json
import joblib

from datetime import datetime, timezone

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import GradientBoostingRegressor

from app.ml.dataset import FEATURE_COLUMNS
from app.ml.train import evaluate_models


MODEL_DIR = os.path.join(
    os.path.dirname(__file__),
    "models"
)

os.makedirs(MODEL_DIR, exist_ok=True)


def get_model(model_name):

    if model_name == "Linear Regression":
        return LinearRegression()

    if model_name == "Random Forest":
        return RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_split=4,
            min_samples_leaf=2,
            random_state=42
        )

    if model_name == "Gradient Boosting":
        return GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            random_state=42
        )

    raise ValueError(f"Unknown model: {model_name}")


def train_and_save_models(datasets, verified_data_pipeline=False):

    if not verified_data_pipeline:
        raise ValueError(
            "Models can only be saved using the verified-data pipeline."
        )

    saved_results = []

    for dataset in datasets:

        business_id = int(dataset["business_id"])
        product_id = int(dataset["product_id"])

        product_name = dataset["product_name"]

        # Evaluate candidate models.
        results = evaluate_models(dataset)

        # Moving Average is a baseline, not a trained ML model.
        results = results[
            results["model"] != "Moving Average"
        ]

        # Select model with lowest MAE.
        best_result = results.sort_values(
            by=["MAE", "RMSE"]
        ).iloc[0]

        best_model_name = best_result["model"]

        # Use all available historical feature rows.
        X_train = dataset["X_train"]
        X_test = dataset["X_test"]

        import pandas as pd

        X_all = pd.concat(
            [X_train, X_test],
            ignore_index=True
        )

        y_all = pd.concat(
            [dataset["y_train"], dataset["y_test"]],
            ignore_index=True
        )

        # Train selected model on all available data.
        model = get_model(best_model_name)

        model.fit(X_all, y_all)

        model_filename = (
            f"business_{business_id}_"
            f"product_{product_id}.joblib"
        )

        model_path = os.path.join(
            MODEL_DIR,
            model_filename
        )

        joblib.dump(model, model_path)

        metadata = {
            "business_id": business_id,
            "product_id": product_id,
            "product_name": product_name,
            "model_name": best_model_name,
            "MAE": float(best_result["MAE"]),
            "RMSE": float(best_result["RMSE"]),
            "R2": float(best_result["R2"]),
            "features": FEATURE_COLUMNS,
            "data_version": 3,
            "verified_data_pipeline": True,
            "trained_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "training_records": len(X_all)
        }

        metadata_path = model_path.replace(
            ".joblib",
            ".json"
        )

        with open(
            metadata_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                metadata,
                file,
                indent=4
            )

        saved_results.append(metadata)

    return saved_results

def load_saved_model(business_id, product_id):
    """
    Load a previously saved ML model and its metadata.
    """

    model_filename = (
        f"business_{business_id}_product_{product_id}.joblib"
    )

    model_path = os.path.join(MODEL_DIR, model_filename)

    metadata_path = model_path.replace(".joblib", ".json")

    # Check whether both files exist
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Saved model not found: {model_filename}"
        )

    if not os.path.exists(metadata_path):
        raise FileNotFoundError(
            f"Model metadata not found: {metadata_path}"
        )

    # Load model metadata
    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    # Verify model ownership
    if (
        metadata.get("business_id") != int(business_id)
        or metadata.get("product_id") != int(product_id)
    ):
        raise ValueError("Model metadata does not match requested IDs.")


    # Reject models without verified-data provenance.
    if (
        metadata.get("data_version") != 3
        or metadata.get("verified_data_pipeline") is not True
    ):
        raise ValueError(
            "This model was not trained using the verified-data pipeline. "
            "Retrain it using verified historical sales data."
        )

    # Load trained model
    model = joblib.load(model_path)

    # Verify saved feature metadata
    saved_features = metadata.get("features")

    if saved_features != FEATURE_COLUMNS:
        raise ValueError(
            "Saved model feature configuration does not "
            "match the current forecasting pipeline."
        )

    # Verify the model's expected feature count
    expected_features = len(FEATURE_COLUMNS)

    if getattr(model, "n_features_in_", None) != expected_features:
        raise ValueError(
            "Saved model feature count does not match "
            "the current forecasting pipeline."
        )

    # Verify feature ordering when available
    model_features = getattr(model, "feature_names_in_", None)

    if model_features is not None:
        if list(model_features) != FEATURE_COLUMNS:
            raise ValueError(
                "Saved model feature ordering does not match "
                "the current forecasting pipeline."
            )

    return model, metadata