
import math

from datetime import timedelta

from app import create_app
from app.ml.forecast_service import generate_forecast


app = create_app()


with app.app_context():

    business_id = 1

    product_ids = [1, 2, 3, 4, 5]

    print("\nSEVEN-DAY DEMAND FORECAST")
    print("=" * 70)

    for product_id in product_ids:

        print(f"\nTesting Product {product_id}")

        forecasts = generate_forecast(
            business_id=business_id,
            product_id=product_id,
            forecast_days=7
        )

        assert len(forecasts) == 7

        product_name = forecasts[0]["product_name"]
        model_name = forecasts[0]["model_name"]

        print(f"Product: {product_name}")
        print(f"Model: {model_name}")
        print("-" * 70)

        dates = []

        for forecast in forecasts:

            predicted_demand = float(
                forecast["predicted_demand"]
            )

            forecast_date = forecast["forecast_date"]

            # Validate product ID
            assert forecast["product_id"] == product_id

            # Validate prediction
            assert math.isfinite(predicted_demand)

            assert predicted_demand >= 0

            # Validate model name
            assert forecast["model_name"] == model_name

            dates.append(forecast_date)

            print(
                f"Date: {forecast_date} | "
                f"Demand: {predicted_demand:.2f} units"
            )

        # Verify unique dates
        assert len(set(dates)) == 7

        # Verify consecutive dates
        assert all(
            (dates[i] - dates[i - 1]) == timedelta(days=1)
            for i in range(1, len(dates))
        )

        print("\nValidation Results:")
        print("[PASS] Seven predictions generated")
        print("[PASS] Product ID verified")
        print("[PASS] Predictions are finite")
        print("[PASS] No negative predictions")
        print("[PASS] Model name consistent")
        print("[PASS] Forecast dates are unique")
        print("[PASS] Forecast dates are consecutive")

        print("\nProduct forecast validation: SUCCESS")

    print("\n" + "=" * 70)
    print("ALL FIVE PRODUCTS FORECASTED SUCCESSFULLY!")
    print("=" * 70)