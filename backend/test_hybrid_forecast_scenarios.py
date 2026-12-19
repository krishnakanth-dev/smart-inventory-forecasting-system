from sqlalchemy import text

from app import create_app, db
from app.ml.forecast_service import generate_forecast


app = create_app()

with app.app_context():

    # Safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError(
            "Wrong database! Forecast testing cancelled."
        )

    business_id = 5

    test_cases = [
        {
            "name": "Shirt D",
            "product_id": 24,
            "expected_method": "Similar Product Estimate"
        },
        {
            "name": "Shirt E",
            "product_id": 25,
            "expected_method": "Hybrid Forecast"
        }
    ]

    for test in test_cases:

        print("\n" + "=" * 50)
        print("TESTING:", test["name"])
        print("=" * 50)

        forecasts = generate_forecast(
            business_id=business_id,
            product_id=test["product_id"],
            forecast_days=7
        )

        print("Expected method:", test["expected_method"])

        actual_method = forecasts[0]["model_name"]

        print("Actual method:", actual_method)

        print("\nGenerated forecasts:")

        for forecast in forecasts:

            print(
                forecast["forecast_date"],
                "| Demand:",
                forecast["predicted_demand"]
            )

        # Verify the forecasting method
        assert actual_method == test["expected_method"], (
            f"Expected {test['expected_method']}, "
            f"but received {actual_method}"
        )

        assert len(forecasts) == 7

        assert all(
            forecast["predicted_demand"] >= 0
            for forecast in forecasts
        )

        print("\nTEST PASSED!")

    print("\nALL HYBRID FORECASTING TESTS PASSED!")