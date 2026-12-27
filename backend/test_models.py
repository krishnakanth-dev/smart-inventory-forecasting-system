import pandas as pd
from app import create_app

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data
from app.ml.train import evaluate_models


app = create_app()

with app.app_context():

    business_id = 5

    # Step 1: Load historical data.
    sales_data = load_sales_data(business_id)

    # Step 2: Preprocess data.
    processed_data = prepare_daily_demand(sales_data)

    # Step 3: Generate features.
    featured_data = create_features(processed_data)

    # Step 4: Prepare datasets.
    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    print("\nMODEL PERFORMANCE COMPARISON")
    print("================================")

    all_results = []

    # Step 5: Train and evaluate models for each product.
    for dataset in datasets:

        print("\nProduct:", dataset["product_name"])

        results = evaluate_models(dataset)

        print(results.to_string(index=False))

        results["product_name"] = dataset["product_name"]

        all_results.append(results)

    # Combine all results.
    final_results = pd.concat(
        all_results,
        ignore_index=True
    )

    print("\nCOMPLETE MODEL EVALUATION")
    print("================================")

    print(final_results.to_string(index=False))

    print("\nModel evaluation completed successfully!")
