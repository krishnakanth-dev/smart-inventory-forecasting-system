from datetime import date, timedelta
import math

from app import create_app, db
from app.ml.forecast_service import generate_forecast

app = create_app()

products = {
    1: "Rice",
    2: "Sugar",
    3: "Cooking Oil",
    4: "Milk",
    5: "Wheat Flour"
}

forecast_periods = [7, 14, 30]

with app.app_context():

    # Safety check: use the intended production database
    assert (
        db.engine.url.database == "smart_inventory_db"
    ), "Wrong database!"

    print("\nFINAL FORECAST VALIDATION")
    print("=" * 75)

    all_passed = True

    for product_id, product_name in products.items():

        for days in forecast_periods:

            try:
                results = generate_forecast(
                    business_id=1,
                    product_id=product_id,
                    forecast_days=days
                )

                # Check prediction count
                count_valid = len(results) == days

                # Expected dates: tomorrow through the requested period
                expected_dates = [
                    date.today() + timedelta(days=i)
                    for i in range(1, days + 1)
                ]

                actual_dates = [
                    result["forecast_date"]
                    for result in results
                ]

                dates_valid = actual_dates == expected_dates

                # Check predicted demand values
                demands = [
                    float(result["predicted_demand"])
                    for result in results
                ]

                demands_valid = all(
                    math.isfinite(value) and value >= 0
                    for value in demands
                )

                # Check model/method information
                model_name = results[0]["model_name"]

                model_valid = all(
                    result["model_name"] == model_name
                    for result in results
                )

                passed = (
                    count_valid
                    and dates_valid
                    and demands_valid
                    and model_valid
                )

                if not passed:
                    all_passed = False

                print(
                    f"{product_name:<15} | "
                    f"{days:>2}-Day | "
                    f"Count: {'PASS' if count_valid else 'FAIL'} | "
                    f"Dates: {'PASS' if dates_valid else 'FAIL'} | "
                    f"Demand: {'PASS' if demands_valid else 'FAIL'} | "
                    f"Method: {model_name} | "
                    f"{'PASS' if passed else 'FAIL'}"
                )

                if demands:
                    print(
                        f"{'':15} | "
                        f"Minimum: {min(demands):.2f} | "
                        f"Maximum: {max(demands):.2f} | "
                        f"Total: {sum(demands):.2f}"
                    )

            except Exception as error:
                all_passed = False

                print(
                    f"{product_name:<15} | "
                    f"{days:>2}-Day | FAIL | {error}"
                )

            print("-" * 75)

    print("\nFINAL RESULT")
    print("=" * 75)

    if all_passed:
        print("ALL 15 FORECAST VALIDATION TESTS PASSED.")
    else:
        print("SOME VALIDATION TESTS FAILED. Review the output above.")