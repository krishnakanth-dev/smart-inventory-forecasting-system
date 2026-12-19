import numpy as np

from app import create_app

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import FEATURE_COLUMNS

from app.ml.model_manager import load_saved_model


app = create_app()

with app.app_context():

    business_id = 1

    # Step 1: Load historical sales data
    sales_data = load_sales_data(business_id)

    # Step 2: Preprocess daily demand
    processed_data = prepare_daily_demand(sales_data)

    # Step 3: Generate features
    featured_data = create_features(processed_data)

    print("\nLOADED MODEL PREDICTIONS")
    print("=" * 60)

    # Step 4: Load and test each product model
    for product_id in sorted(featured_data["product_id"].unique()):

        product_data = featured_data[
            featured_data["product_id"] == product_id
        ].copy()

        product_data = product_data.dropna(
            subset=FEATURE_COLUMNS
        )

        if product_data.empty:
            print(f"No valid features for product ID {product_id}")
            continue

        # Get the latest available feature record
        latest_record = product_data.iloc[-1]

        # Load saved model and metadata
        model, metadata = load_saved_model(
            business_id,
            product_id
        )

        # Prepare prediction input
        input_data = latest_record[FEATURE_COLUMNS].to_frame().T

        # Generate prediction
        prediction = float(model.predict(input_data)[0])

        # Demand cannot be negative
        prediction = max(0, prediction)

        assert np.isfinite(prediction), "Invalid prediction!"

        assert metadata["business_id"] == business_id
        assert metadata["product_id"] == product_id

        print(f"\nProduct: {metadata['product_name']}")
        print(f"Model: {metadata['model_name']}")
        print(f"Predicted next-day demand: {prediction:.2f} units")
        print("Model loading: Successful")

    print("\nAll saved models loaded and tested successfully!")