from app import create_app
from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data, FEATURE_COLUMNS
app = create_app()

with app.app_context():

    business_id = 5

    # Load and prepare data.
    sales_data = load_sales_data(business_id)

    processed_data = prepare_daily_demand(sales_data)

    featured_data = create_features(processed_data)

    # Inspect eligible records for each product.
    print("\nELIGIBLE RECORDS PER PRODUCT")
    print("--------------------------------")

    for (business_id, product_id), group in featured_data.groupby(
        ["business_id", "product_id"]
    ):
        eligible = group.dropna(
            subset=FEATURE_COLUMNS + ["demand"]
        )

        print(
            group["product_name"].iloc[0],
            "-",
            len(eligible),
            "eligible records"
        )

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

        # Verify dataset dimensions.
        assert len(dataset["X_train"]) > 0
        assert len(dataset["X_test"]) == 20

        # Verify feature and target dimensions.
        assert len(dataset["X_train"]) == len(dataset["y_train"])
        assert len(dataset["X_test"]) == len(dataset["y_test"])

        assert list(dataset["X_train"].columns) == FEATURE_COLUMNS
        assert list(dataset["X_test"].columns) == FEATURE_COLUMNS

    # Only products with sufficient eligible records should be included.
    assert len(datasets) == 3

    # Verify products without sufficient data are excluded.
    processed_products = {
        dataset["product_name"] for dataset in datasets
    }

    assert processed_products == {"Shirt A", "Shirt B", "Shirt C"}

    print("\nAll dataset preparation tests passed!")
