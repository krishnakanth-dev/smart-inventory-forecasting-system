from unittest.mock import patch
from sqlalchemy import text

from app import create_app, db
from app.models import Forecast, Product
from app.ml.forecast_storage import save_forecasts


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Connected database:", database)

    if database != "smart_inventory_test_db":
        raise RuntimeError("SAFETY STOP: Wrong database!")

    business_id = 5

    products = Product.query.filter_by(
        business_id=business_id
    ).all()

    if not products:
        raise RuntimeError("No test products found.")

    def count_forecasts():
        return (
            db.session.query(Forecast)
            .join(Product, Forecast.product_id == Product.product_id)
            .filter(Product.business_id == business_id)
            .count()
        )

    before = count_forecasts()

    print("Forecast records before:", before)

    failures = 0

    with patch(
        "app.ml.forecast_storage.generate_forecast",
        side_effect=ValueError(
            "Insufficient verified historical demand."
        )
    ):

        for product in products:

            try:
                save_forecasts(
                    business_id=business_id,
                    product_id=product.product_id,
                    forecast_days=7
                )

                print("ERROR: Expected failure was not raised.")

            except ValueError as error:

                failures += 1

                print(
                    f"PASS: {product.product_name} rejected:",
                    error
                )

    after = count_forecasts()

    print("\nForecast records after:", after)

    if before == after and failures == len(products):
        print("\nPASS: Failed forecasts did not modify forecast records.")
    else:
        raise AssertionError(
            "Forecast storage safety test failed."
        )

    db.session.remove()
