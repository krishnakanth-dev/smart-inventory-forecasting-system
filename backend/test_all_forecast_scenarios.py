from sqlalchemy import text

from app import create_app, db
from app.ml.forecast_service import generate_forecast


app = create_app()

with app.app_context():

    # Database safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError(
            f"Wrong database: {database}. Test cancelled."
        )

    business_id = 5

    products = [
        (21, "Shirt A"),
        (22, "Shirt B"),
        (23, "Shirt C"),
        (24, "Shirt D"),
        (25, "Shirt E")
    ]

    print("\nCOMPLETE FORECASTING SYSTEM TEST")
    print("=" * 65)

    for product_id, product_name in products:

        print(f"\nTesting: {product_name} (ID: {product_id})")

        forecasts = generate_forecast(
            business_id=business_id,
            product_id=product_id,
            forecast_days=7
        )

        if len(forecasts) != 7:
            raise RuntimeError(
                f"{product_name}: Expected 7 forecasts, "
                f"received {len(forecasts)}."
            )

        print("Forecasting method:", forecasts[0]["model_name"])
        print("Forecast records:", len(forecasts))

        for forecast in forecasts:

            print(
                f"{forecast['forecast_date']} | "
                f"{forecast['predicted_demand']} | "
                f"{forecast['model_name']}"
            )

        print("-" * 65)

    print("\nALL FIVE FORECASTING SCENARIOS TESTED SUCCESSFULLY")