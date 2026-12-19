from sqlalchemy import text

from app import create_app, db
from app.models import Forecast
from app.ml.forecast_storage import save_forecasts


app = create_app()

with app.app_context():

    # Safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError("Wrong database! Test cancelled.")

    business_id = 5

    test_products = [
        {"name": "Shirt A", "product_id": 21},
        {"name": "Shirt B", "product_id": 22},
        {"name": "Shirt C", "product_id": 23},
        {"name": "Shirt D", "product_id": 24},
        {"name": "Shirt E", "product_id": 25}
    ]

    print("\nSAVING ALL PRODUCT FORECASTS")
    print("=" * 55)

    for product in test_products:

        print(f"\nProduct: {product['name']}")

        saved_forecasts = save_forecasts(
            business_id=business_id,
            product_id=product["product_id"],
            forecast_days=7
        )

        print("Forecasts saved:", len(saved_forecasts))

        for forecast in saved_forecasts:
            print(
                forecast.forecast_date,
                "|",
                forecast.predicted_demand,
                "|",
                forecast.model_name
            )

    # Database verification
    print("\nDATABASE VERIFICATION")
    print("=" * 55)

    total_forecasts = 0

    for product in test_products:

        count = Forecast.query.filter_by(
            product_id=product["product_id"]
        ).count()

        print(
            product["name"],
            "| Forecast records:",
            count
        )

        assert count == 7, (
            f"Expected 7 forecasts for {product['name']}, "
            f"found {count}"
        )

        total_forecasts += count

    print("\nTotal forecast records:", total_forecasts)

    assert total_forecasts == 35

    print("\nALL FIVE PRODUCTS SAVED SUCCESSFULLY!")