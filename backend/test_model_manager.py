import os
import json

from app import create_app

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data

from app.ml.model_manager import (
    train_and_save_models,
    MODEL_DIR
)


app = create_app()

with app.app_context():

    business_id = 1

    sales_data = load_sales_data(business_id)

    processed_data = prepare_daily_demand(sales_data)

    featured_data = create_features(processed_data)

    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    saved_results = train_and_save_models(datasets)

    print("\nSAVED MODEL RESULTS")
    print("=" * 60)

    for result in saved_results:

        print("\nProduct:", result["product_name"])

        print("Selected model:", result["model_name"])

        print("MAE:", result["MAE"])

        print("RMSE:", result["RMSE"])

        print("R2:", result["R2"])

        print(
            "Training records:",
            result["training_records"]
        )

        model_filename = (
            f"business_{business_id}_"
            f"product_{result['product_id']}.joblib"
        )

        metadata_filename = model_filename.replace(
            ".joblib",
            ".json"
        )

        assert os.path.exists(
            os.path.join(MODEL_DIR, model_filename)
        )

        assert os.path.exists(
            os.path.join(MODEL_DIR, metadata_filename)
        )

        with open(
            os.path.join(MODEL_DIR, metadata_filename),
            "r",
            encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        assert metadata["business_id"] == business_id

    assert len(saved_results) == 5

    print("\nAll five models saved successfully!")