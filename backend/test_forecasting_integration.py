from sqlalchemy import text

from app import create_app, db
from app.ml.data_loader import load_sales_data
from app.ml.verified_data import prepare_verified_daily_demand
from app.ml.forecast_service import generate_forecast
from app.models import Product


app = create_app()

with app.app_context():

    # 1. Safety check: never test against production.
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("\nConnected database:", database)

    if database != "smart_inventory_test_db":
        raise RuntimeError(
            "SAFETY STOP: This test must use smart_inventory_test_db."
        )

    print("PASS: Test database confirmed.")

    # 2. Inspect test business.
    business_id = 5

    products = Product.query.filter_by(
        business_id=business_id
    ).order_by(Product.product_id).all()

    print("\nProducts found:", len(products))

    if not products:
        raise RuntimeError("No test products found.")

    # 3. Load actual sales.
    sales_data = load_sales_data(business_id)

    print("Sales records:", len(sales_data))

    # 4. Prepare verified daily demand.
    verified_data = prepare_verified_daily_demand(
        business_id=business_id,
        sales_data=sales_data
    )

    print(
        "Verified daily records:",
        len(verified_data)
    )

    print("\nVerified demand by product:")

    print(
        verified_data.groupby(
            ["product_id", "product_name"]
        )["demand"].sum()
    )

    # 5. Test forecast generation.
    print("\nTESTING FORECAST GENERATION")
    print("=" * 50)

    for product in products:

        print(
            f"\nProduct: {product.product_name}"
        )

        try:
            predictions = generate_forecast(
                business_id=business_id,
                product_id=product.product_id,
                forecast_days=7
            )

            print(
                "Generated forecasts:",
                len(predictions)
            )

            print(
                "Model:",
                predictions[0]["model_name"]
            )

            print("PASS: Forecast generated.")

        except ValueError as error:

            print(
                "Forecast correctly rejected:",
                str(error)
            )

    print("\nFORECASTING INTEGRATION TEST COMPLETED")

    db.session.remove()