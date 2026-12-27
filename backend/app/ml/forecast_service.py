from datetime import date, timedelta

import pandas as pd

from app.models import Product

from app.ml.data_loader import (
    load_sales_data,
    load_similar_products_sales
)

from app.ml.verified_data import prepare_verified_daily_demand
from app.ml.model_manager import load_saved_model
from app.ml.dataset import FEATURE_COLUMNS

from app.ml.similarity import find_similar_products
from app.ml.cold_start import estimate_demand_from_similar_products


def generate_forecast(business_id, product_id, forecast_days=7):

    # 1. Validate forecast period
    if forecast_days not in [7, 14, 30]:
        raise ValueError(
            "Forecast period must be 7, 14, or 30 days."
        )

    # 2. Verify product belongs to business
    target_product = Product.query.filter_by(
        product_id=product_id,
        business_id=business_id
    ).first()

    if not target_product:
        raise ValueError(
            "Product not found in your business."
        )

    # 3. Load business sales
    sales_data = load_sales_data(business_id)



    # 4. Prepare verified daily demand
    verified_data = prepare_verified_daily_demand(
        business_id=business_id,
        sales_data=sales_data
    )

    product_history = verified_data[
        verified_data["product_id"] == product_id
    ].copy()

    product_history = product_history.sort_values(
        "date"
    ).reset_index(drop=True)

    if product_history.empty:
        raise ValueError(
            "No verified historical demand is available "
            "for this product."
        )

    history_days = len(product_history)

    last_verified_date = pd.Timestamp(
        product_history["date"].max()
    ).date()

        # 5. Use the selected verified forecasting method
    # when enough verified history exists.
    if history_days >= 15:

        try:
            model, metadata = load_saved_model(
                business_id,
                product_id
            )

            predictions = []

            history = product_history[
                "demand"
            ].astype(float).tolist()

            last_date = pd.Timestamp(
                product_history["date"].max()
            )

            model_type = metadata["model_type"]
            model_name = metadata["model_name"]

            for day in range(1, forecast_days + 1):

                forecast_date = last_date + pd.Timedelta(
                    days=day
                )

                if model_type == "baseline":

                    if model_name != "Moving Average":
                        raise ValueError(
                            "Unsupported baseline forecasting method."
                        )

                    # Seven-day Moving Average.
                    predicted_demand = sum(
                        history[-7:]
                    ) / 7

                    data_source = "verified_baseline"

                elif model_type == "ml":

                    features = {
                        "lag_1": history[-1],
                        "lag_2": history[-2],
                        "lag_3": history[-3],
                        "lag_7": history[-7],
                        "lag_14": history[-14],

                        "rolling_mean_7": sum(
                            history[-7:]
                        ) / 7,

                        "rolling_mean_14": sum(
                            history[-14:]
                        ) / 14,

                        "day_of_week": forecast_date.day_of_week,
                        "day_of_month": forecast_date.day,
                        "month": forecast_date.month,

                        "is_weekend": int(
                            forecast_date.day_of_week >= 5
                        ),

                        "season": {
                            1: 0, 2: 0, 11: 0, 12: 0,
                            3: 1, 4: 1, 5: 1,
                            6: 2, 7: 2, 8: 2, 9: 2,
                            10: 3
                        }[forecast_date.month],

                        "is_month_start": int(
                            forecast_date.day <= 5
                        )
                    }

                    input_data = pd.DataFrame(
                        [[features[column] for column in FEATURE_COLUMNS]],
                        columns=FEATURE_COLUMNS
                    )

                    predicted_demand = float(
                        model.predict(input_data)[0]
                    )

                    data_source = "verified_ml"

                else:
                    raise ValueError(
                        "Unknown forecasting model type."
                    )

                # Demand cannot be negative.
                predicted_demand = round(
                    max(0, predicted_demand), 2
                )

                # Include each prediction in subsequent calculations.
                history.append(predicted_demand)

                predictions.append({
                    "business_id": business_id,
                    "product_id": product_id,
                    "product_name": target_product.product_name,
                    "model_name": model_name,
                    "data_source": data_source,
                    "forecast_date": forecast_date.date(),
                    "predicted_demand": predicted_demand
                })

            return predictions

        except FileNotFoundError:
            print(
                "Saved forecasting method not found. "
                "Using verified-data fallback."
            )

        except ValueError as error:

            error_message = str(error)

            if (
                "not trained using the verified-data pipeline"
                in error_message
                or "previous data pipeline"
                in error_message
            ):
                print(
                    "Incompatible model detected. "
                    "Using verified-data fallback."
                )
            else:
                raise

    # 6. Cold-start / hybrid fallback
    similar_products = find_similar_products(
        business_id,
        product_id
    )

    if not similar_products:
        raise ValueError(
            "A trained forecasting model or sufficient sales "
            "history is not available. No suitable similar "
            "products were found. Add more products in the "
            "same category with sales history to enable "
            "demand estimation."
        )

    similar_product_ids = [
        product.product_id
        for product in similar_products
    ]

    similar_sales = load_similar_products_sales(
        business_id,
        similar_product_ids
    )

    similar_sales = prepare_verified_daily_demand(
    business_id=business_id,
    sales_data=similar_sales
)

    estimate = estimate_demand_from_similar_products(
        target_product=target_product,
        similar_products=similar_products,
        sales_data=similar_sales,
        target_sales_data=product_history
    )

    predictions = []

    for day in range(1, forecast_days + 1):

        forecast_date = last_verified_date + timedelta(days=day)

        predictions.append({
            "business_id": business_id,
            "product_id": product_id,
            "product_name": target_product.product_name,
            "model_name": estimate["method"],
            "data_source": "verified_similar_products",
            "forecast_date": forecast_date,
            "predicted_demand": estimate[
            "average_daily_demand"
            ]
        })
    return predictions