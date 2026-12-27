from app import create_app

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data

app = create_app()

with app.app_context():

    business_id = 5

    sales_data = load_sales_data(business_id)

    processed_data = prepare_daily_demand(sales_data)

    featured_data = create_features(processed_data)

    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    print("\nDEMAND PATTERN ANALYSIS")
    print("=" * 60)

    for dataset in datasets:

        product_name = dataset["product_name"]

        actual = dataset["y_test"]

        print("\nProduct:", product_name)
        print("-" * 40)

        print("Minimum demand:", actual.min())
        print("Maximum demand:", actual.max())
        print("Average demand:", round(actual.mean(), 2))
        print("Standard deviation:", round(actual.std(), 2))
        print("Unique demand values:", actual.nunique())

        print("\nActual testing demand:")

        print(actual.tolist())

        print("\nLast 10 historical demand values:")

        print(
            dataset["y_train"].tail(10).tolist()
        )

    print("\nDemand pattern analysis completed!")
