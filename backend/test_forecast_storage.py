from app import create_app
from app.models import Forecast
from app.ml.forecast_storage import save_forecasts

app = create_app()

with app.app_context():

    business_id = 1
    product_ids = [1, 2, 3, 4, 5]

    print("\nFORECAST DATABASE STORAGE TEST")
    print("=" * 65)

    for product_id in product_ids:

        # First save
        saved_forecasts = save_forecasts(
            business_id=business_id,
            product_id=product_id,
            forecast_days=7
        )

        assert len(saved_forecasts) == 7

        # Verify records directly from MySQL
        database_records = Forecast.query.filter_by(
            product_id=product_id
        ).order_by(Forecast.forecast_date).all()

        expected_dates = {
            item.forecast_date for item in saved_forecasts
        }

        matching_records = [
            record for record in database_records
            if record.forecast_date in expected_dates
        ]

        assert len(matching_records) == 7

        # Save again to test duplicate prevention
        save_forecasts(
            business_id=business_id,
            product_id=product_id,
            forecast_days=7
        )

        # Verify that the same seven dates still have seven records
        final_records = Forecast.query.filter(
            Forecast.product_id == product_id,
            Forecast.forecast_date.in_(expected_dates)
        ).all()

        assert len(final_records) == 7

        assert all(
            record.predicted_demand is not None
            and record.predicted_demand >= 0
            for record in final_records
        )

        print(f"\nProduct ID: {product_id}")
        print(f"Forecast records saved: {len(matching_records)}")
        print("Duplicate prevention: Successful")
        print("Database verification: Successful")

    print("\nAll forecast storage tests passed!")