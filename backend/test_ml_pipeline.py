from app import create_app
from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand

app = create_app()

with app.app_context():

    business_id = 5

    # Step 1: Load historical sales from MySQL
    sales_data = load_sales_data(business_id)

    print("\nSTEP 1: MYSQL DATA")
    print("----------------------------")
    print("Records:", len(sales_data))

    # Step 2: Preprocess historical sales
    processed_data = prepare_daily_demand(sales_data)

    print("\nSTEP 2: PREPROCESSED DATA")
    print("----------------------------")
    print(processed_data.head(10).to_string(index=False))

    # Step 3: Validate results
    print("\nSTEP 3: VALIDATION")
    print("----------------------------")

    assert not processed_data.empty

    assert (
        processed_data["business_id"] == business_id
    ).all()

    assert processed_data["demand"].isna().sum() == 0

    assert (processed_data["demand"] >= 0).all()

    print("Business isolation: Passed")
    print("Missing demand values: 0")
    print("Negative demand values: 0")

    print("\nPRODUCT-WISE RECORD COUNTS")
    print("----------------------------")

    print(
        processed_data.groupby("product_name").size()
    )

    print("\nTotal demand:", processed_data["demand"].sum())

    print("\nML preprocessing pipeline test completed!")