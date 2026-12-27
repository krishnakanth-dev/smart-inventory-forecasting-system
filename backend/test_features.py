from app import create_app
from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features

app = create_app()

with app.app_context():

    business_id = 5

    # Step 1: Load MySQL data
    sales_data = load_sales_data(business_id)

    # Step 2: Preprocess data
    processed_data = prepare_daily_demand(sales_data)

    # Step 3: Generate features
    featured_data = create_features(processed_data)

    print("\nFEATURE ENGINEERING RESULTS")
    print("--------------------------------")

    print(featured_data.head(20).to_string(index=False))

    print("\nFEATURE COLUMNS")
    print("--------------------------------")

    print(featured_data.columns.tolist())

    # Validate feature generation
    required_features = [
        "lag_1",
        "lag_7",
        "lag_14",
        "rolling_mean_7",
        "rolling_mean_14",
        "day_of_week",
        "day_of_month",
        "month"
    ]

    for feature in required_features:
        assert feature in featured_data.columns

        # Inspect actual records and missing historical features.
    print("\nPRODUCT FEATURE SUMMARY")
    print("--------------------------------")

    for product_id, group in featured_data.groupby("product_id"):

        print("\nProduct:", group["product_name"].iloc[0])
        print("Total records:", len(group))
        print("Missing lag_14:", group["lag_14"].isna().sum())
        print("Missing rolling_mean_14:", group["rolling_mean_14"].isna().sum())
        print("First date:", group["date"].min().date())
        print("Last date:", group["date"].max().date())

    # First 14 records per product should have incomplete
    # historical features because 14 previous days are unavailable.
    for _, group in featured_data.groupby("product_id"):
        assert group.iloc[:14]["lag_14"].isna().all()
        assert group.iloc[14:]["lag_14"].notna().all()

    print("\nAll feature engineering tests passed!")
