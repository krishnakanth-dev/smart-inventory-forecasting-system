import os
import json
import joblib
import tempfile
import uuid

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

ML_MODEL_NAMES = {
    "Linear Regression",
    "Random Forest",
    "Gradient Boosting"
}

BASELINE_MODEL_NAMES = {
    "Moving Average"
}

SUPPORTED_MODEL_NAMES = (
    ML_MODEL_NAMES | BASELINE_MODEL_NAMES
)

def save_model_artifacts(
    model_path,
    metadata_path,
    metadata,
    model=None
):
    """
    Save versioned model artifacts safely.

    Existing model artifacts are never overwritten.
    Metadata is replaced last and acts as the commit marker.
    """

    os.makedirs(MODEL_DIR, exist_ok=True)

    with tempfile.TemporaryDirectory(
        dir=MODEL_DIR
    ) as temp_dir:

        temporary_metadata_path = os.path.join(
            temp_dir,
            "metadata.json"
        )

        new_model_path = None

        # Generate a unique filename for each ML model version.
        if model is not None:

            model_filename = (
                f"{os.path.splitext(os.path.basename(model_path))[0]}_"
                f"{uuid.uuid4().hex}.joblib"
            )

            new_model_path = os.path.join(
                MODEL_DIR,
                model_filename
            )

            temporary_model_path = os.path.join(
                temp_dir,
                "model.joblib"
            )

            # Save the model to a temporary file.
            joblib.dump(
                model,
                temporary_model_path
            )

            # Publish the new version without overwriting old artifacts.
            os.replace(
                temporary_model_path,
                new_model_path
            )

            metadata["model_filename"] = model_filename

        else:

            # Baseline models do not require serialized ML artifacts.
            metadata.pop("model_filename", None)

        try:

            # Prepare metadata.
            with open(
                temporary_metadata_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    metadata,
                    file,
                    indent=4
                )

            # Metadata replacement activates the new model version.
            os.replace(
                temporary_metadata_path,
                metadata_path
            )

        except Exception:

            # Remove the newly published artifact if activation fails.
            if new_model_path and os.path.exists(new_model_path):
                os.remove(new_model_path)

            raise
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

        # Evaluate ML models and the Moving Average baseline.
        results = evaluate_models(dataset)

        if results.empty:
            raise ValueError(
                f"No evaluation results available for product {product_id}."
            )

        # Select the method with the lowest MAE.
        best_result = results.sort_values(
            by=["MAE", "RMSE"]
        ).iloc[0]

        best_method_name = best_result["model"]

        # Reject unsupported forecasting methods.
        if best_method_name not in SUPPORTED_MODEL_NAMES:
            raise ValueError(
                f"Unsupported forecasting method: {best_method_name}"
            )

        # Combine all available historical feature rows.
        import pandas as pd

        X_all = pd.concat(
            [
                dataset["X_train"],
                dataset["X_test"]
            ],
            ignore_index=True
        )

        y_all = pd.concat(
            [
                dataset["y_train"],
                dataset["y_test"]
            ],
            ignore_index=True
        )

        model_filename = (
            f"business_{business_id}_"
            f"product_{product_id}.joblib"
        )

        model_path = os.path.join(
            MODEL_DIR,
            model_filename
        )

        # Determine whether the selected method is an ML model.

        if best_method_name in ML_MODEL_NAMES:

            # Train the selected ML model on all available data.
            model = get_model(best_method_name)
            model.fit(X_all, y_all)

            model_type = "ml"

        else:

            # Moving Average is a forecasting baseline.
            # It does not require a serialized ML model.
            model = None

            # Any existing joblib file is deliberately preserved.
            model_type = "baseline"

        metadata = {
            "business_id": business_id,
            "product_id": product_id,
            "product_name": product_name,
            "model_name": best_method_name,
            "model_type": model_type,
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

        # Build the metadata file path.
        metadata_path = model_path.replace(
            ".joblib",
            ".json"
        )

        # Save model and metadata safely.
        save_model_artifacts(
            model_path=model_path,
            metadata_path=metadata_path,
            metadata=metadata,
            model=model
        )


        saved_results.append(metadata)

        print(
            f"Selected {best_method_name} for "
            f"{product_name} (MAE: {metadata['MAE']:.3f})"
        )

    return saved_results

def load_saved_model(business_id, product_id):
    """
    Load the selected forecasting method and its metadata.

    Returns:
        (model, metadata) for ML models.
        (None, metadata) for Moving Average baseline.
    """

    # The metadata filename remains fixed for each product.
    base_filename = (
        f"business_{business_id}_product_{product_id}.joblib"
    )

    base_model_path = os.path.join(
        MODEL_DIR,
        base_filename
    )

    metadata_path = base_model_path.replace(".joblib", ".json")

    if not os.path.exists(metadata_path):
        raise FileNotFoundError(
            f"Model metadata not found: {metadata_path}"
        )

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    # Verify model ownership.
    if (
        metadata.get("business_id") != int(business_id)
        or metadata.get("product_id") != int(product_id)
    ):
        raise ValueError(
            "Model metadata does not match requested IDs."
        )

    # Verify verified-data provenance.
    if (
        metadata.get("data_version") != 3
        or metadata.get("verified_data_pipeline") is not True
    ):
        raise ValueError(
            "This model was not trained using the verified-data pipeline. "
            "Retrain it using verified historical sales data."
        )

    # Verify selected forecasting method.
    model_type = metadata.get("model_type")
    model_name = metadata.get("model_name")

    # Support older ML metadata that did not store model_type.
    if model_type is None and model_name in ML_MODEL_NAMES:
        model_type = "ml"

    # Validate baseline metadata.
    if model_type == "baseline":

        if model_name not in BASELINE_MODEL_NAMES:
            raise ValueError(
                "Invalid baseline model metadata."
            )

        return None, metadata

    # Validate ML model metadata.
    if model_type == "ml":

        if model_name not in ML_MODEL_NAMES:
            raise ValueError(
                "Invalid ML model metadata."
            )

    else:

        raise ValueError(
            "Unknown or missing forecasting model type."
        )

    # Read the versioned filename.
    # Fall back to the original filename for older saved models.
    model_filename = metadata.get(
        "model_filename",
        base_filename
    )

    # Reject unsafe or invalid filenames.
    if (
        not isinstance(model_filename, str)
        or not model_filename
        or os.path.basename(model_filename) != model_filename
        or "/" in model_filename
        or "\\" in model_filename
        or not model_filename.endswith(".joblib")
    ):
        raise ValueError(
            "Invalid saved model filename in metadata."
        )

    model_path = os.path.join(
        MODEL_DIR,
        model_filename
    )

    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Saved model not found: {model_filename}"
        )

    # Verify saved feature metadata.
    saved_features = metadata.get("features")

    if saved_features != FEATURE_COLUMNS:
        raise ValueError(
            "Saved model feature configuration does not "
            "match the current forecasting pipeline."
        )

    # Load trained ML model.
    model = joblib.load(model_path)

    expected_features = len(FEATURE_COLUMNS)

    if getattr(model, "n_features_in_", None) != expected_features:
        raise ValueError(
            "Saved model feature count does not match "
            "the current forecasting pipeline."
        )

    # Verify feature ordering when available.
    model_features = getattr(model, "feature_names_in_", None)

    if model_features is not None:
        if list(model_features) != FEATURE_COLUMNS:
            raise ValueError(
                "Saved model feature ordering does not match "
                "the current forecasting pipeline."
            )

    return model, metadata