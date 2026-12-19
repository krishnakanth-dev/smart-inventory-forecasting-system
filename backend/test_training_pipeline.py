from sqlalchemy import text

from app import create_app, db

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError("Wrong database. Test cancelled.")

    business_id = 5

    # 1. Load sales
    sales_data = load_sales_data(business_id)

    print("Sales records:", len(sales_data))

    # 2. Prepare daily demand
    processed_data = prepare_daily_demand(sales_data)

    print("Daily demand records:", len(processed_data))

    # 3. Generate features
    featured_data = create_features(processed_data)

    print("Feature records:", len(featured_data))

    # 4. Prepare datasets
    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    print("\nTRAINING ELIGIBILITY")
    print("=" * 45)

    for dataset in datasets:

        print("Product:", dataset["product_name"])
        print("Product ID:", dataset["product_id"])
        print("Training records:", len(dataset["X_train"]))
        print("Testing records:", len(dataset["X_test"]))
        print("-" * 35)

    print("Eligible products:", len(datasets))