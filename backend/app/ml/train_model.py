
from app.ml.data_loader import load_sales_data
from app.ml.verified_data import prepare_verified_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data
from app.ml.model_manager import train_and_save_models


def train_models_for_business(business_id):

    print("\nSTARTING MODEL TRAINING")
    print("=" * 60)

    # 1. Load historical sales
    sales_data = load_sales_data(business_id)

    if sales_data.empty:
        raise ValueError(
            f"No sales data found for business {business_id}."
        )

    print("Sales records loaded:", len(sales_data))

    # 2. Prepare only verified daily demand
    processed_data = prepare_verified_daily_demand(
        business_id=business_id,
        sales_data=sales_data
    )

    print("Verified daily demand records:", len(processed_data))

    # 3. Generate historical features
    featured_data = create_features(processed_data)

    print("Feature records:", len(featured_data))

    # 4. Prepare training and testing datasets
    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    if not datasets:
        raise ValueError(
            "Not enough consecutive verified historical data "
            "for model training. Each product needs more than "
            "20 complete feature records after feature generation. "
            "Confirm additional historical sales dates first."
        )

    print("Products eligible for training:", len(datasets))

    # 5. Train and save models
    saved_models = train_and_save_models(
    datasets,
    verified_data_pipeline=True
)
    print("\nTRAINING COMPLETED")
    print("=" * 60)

    for model in saved_models:

        print(
            f"Product: {model['product_name']} | "
            f"Product ID: {model['product_id']}"
        )

        print("Selected model:", model["model_name"])
        print("MAE:", model["MAE"])
        print("RMSE:", model["RMSE"])
        print("R2:", model["R2"])
        print("Training records:", model["training_records"])

        print("-" * 40)

    return saved_models