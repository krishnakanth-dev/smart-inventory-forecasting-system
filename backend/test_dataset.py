from app import create_app
from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data

app = create_app()

with app.app_context():

    business_id = 1

    # Load and prepare data.
    sales_data = load_sales_data(business_id)

    processed_data = prepare_daily_demand(sales_data)

    featured_data = create_features(processed_data)

    # Prepare training and testing datasets.
    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    print("\nTRAINING AND TESTING DATA")
    print("--------------------------------")

    for dataset in datasets:

        print("\nProduct:", dataset["product_name"])

        print("Training records:", len(dataset["X_train"]))

        print("Testing records:", len(dataset["X_test"]))

        print(
            "Training period:",
            dataset["train_dates"].min().date(),
            "to",
            dataset["train_dates"].max().date()
        )

        print(
            "Testing period:",
            dataset["test_dates"].min().date(),
            "to",
            dataset["test_dates"].max().date()
        )

        # Verify chronological separation.
        assert (
            dataset["train_dates"].max()
            < dataset["test_dates"].min()
        )

        assert len(dataset["X_train"]) == 56
        assert len(dataset["X_test"]) == 20

    assert len(datasets) == 5

    print("\nAll dataset preparation tests passed!")