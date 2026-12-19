from app import db
from app.models import Forecast
from app.ml.forecast_service import generate_forecast


def save_forecasts(business_id, product_id, forecast_days=7):

    # Generate predictions first.
    # If generation fails, no database records are changed.
    forecast_results = generate_forecast(
        business_id=business_id,
        product_id=product_id,
        forecast_days=forecast_days
    )

    try:
        saved_forecasts = []

        for item in forecast_results:

            existing_forecast = Forecast.query.filter_by(
                product_id=product_id,
                forecast_date=item["forecast_date"]
            ).first()

            if existing_forecast:

                existing_forecast.model_name = item["model_name"]

                existing_forecast.predicted_demand = (
                    item["predicted_demand"]
                )

                existing_forecast.data_source = (
                    item["data_source"]
                )

                # Refresh timestamp when replacing an existing forecast.
                existing_forecast.generated_at = (
                    db.func.current_timestamp()
                )

                saved_forecasts.append(existing_forecast)

            else:

                new_forecast = Forecast(
                    product_id=product_id,
                    model_name=item["model_name"],
                    data_source=item["data_source"],
                    forecast_date=item["forecast_date"],
                    predicted_demand=item["predicted_demand"]
                )

                db.session.add(new_forecast)
                saved_forecasts.append(new_forecast)

        db.session.commit()

        return saved_forecasts

    except Exception:
        db.session.rollback()
        raise