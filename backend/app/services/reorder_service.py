import math
import pandas as pd
from datetime import date, timedelta


from app.models import Product, Inventory, Forecast
from app.ml.data_loader import load_sales_data
from app.ml.verified_data import prepare_verified_daily_demand



def calculate_maximum_stock(
    product_history,
    lead_time,
    service_level_z=1.65,
    review_period=7,
    history_days=90
):
    """
    Calculate maximum stock using the latest 90 days of demand.

    Maximum Stock =
    Average Daily Demand * (Lead Time + Review Period)
    + Safety Stock
    """

    if product_history.empty:
        raise ValueError("No historical demand available.")

    if lead_time is None or lead_time <= 0:
        raise ValueError("Lead time must be positive.")

    if review_period <= 0 or history_days <= 1:
        raise ValueError("Invalid review or history period.")

    if service_level_z <= 0:
        raise ValueError("Service level factor must be positive.")

    # Define the latest 90-day period
    today = date.today()
    start_date = today - timedelta(days=history_days - 1)

    history = product_history.copy()

    history["date"] = pd.to_datetime(history["date"]).dt.normalize()

    # Keep only records from the latest 90 days
    history = history[
        (history["date"] >= pd.Timestamp(start_date))
        & (history["date"] <= pd.Timestamp(today))
    ]

    if history.empty or history["demand"].sum() <= 0:
        raise ValueError(
            "No sales recorded during the latest 90 days."
        )

    # Create a complete 90-day demand series
    daily_demand = (
        history.set_index("date")["demand"]
        .reindex(
            pd.date_range(
                start=start_date,
                end=today,
                freq="D"
            ),
            fill_value=0
        )
    )

    average_daily_demand = float(daily_demand.mean())
    demand_std = float(daily_demand.std(ddof=1))

    if not math.isfinite(average_daily_demand):
        raise ValueError("Unable to calculate average daily demand.")

    if not math.isfinite(demand_std):
        raise ValueError("Unable to calculate demand variability.")

    # Calculate protection period
    protection_period = lead_time + review_period

    # Calculate safety stock
    safety_stock = (
        service_level_z
        * demand_std
        * math.sqrt(protection_period)
    )

    # Calculate maximum stock
    maximum_stock = math.ceil(
        average_daily_demand * protection_period
        + safety_stock
    )

    return {
        "average_daily_demand": round(average_daily_demand, 2),
        "demand_std": round(demand_std, 2),
        "safety_stock": round(safety_stock, 2),
        "lead_time": lead_time,
        "review_period": review_period,
        "history_days": history_days,
        "maximum_stock": maximum_stock
    }

def calculate_maximum_stock_from_verified_history(
    product_history,
    lead_time,
    service_level_z=1.65,
    review_period=7,
    history_days=90
):
    """
    Calculate maximum stock using verified historical demand only.

    Unverified dates are never treated as zero-demand dates.
    """

    if product_history.empty:
        raise ValueError("No verified historical demand available.")

    if lead_time is None or lead_time <= 0:
        raise ValueError("Lead time must be positive.")

    if review_period <= 0 or history_days <= 1:
        raise ValueError("Invalid review or history period.")

    if service_level_z <= 0:
        raise ValueError("Service level factor must be positive.")

    required_columns = {"date", "demand"}

    if not required_columns.issubset(product_history.columns):
        raise ValueError("Verified demand data has missing columns.")

    history = product_history[["date", "demand"]].copy()

    history["date"] = pd.to_datetime(
        history["date"],
        errors="raise"
    ).dt.normalize()

    history["demand"] = pd.to_numeric(
        history["demand"],
        errors="raise"
    )

    if (
        history["demand"].isna().any()
        or (history["demand"] < 0).any()
        or not history["demand"].map(math.isfinite).all()
    ):
        raise ValueError("Invalid verified demand values.")

    if history["date"].duplicated().any():
        raise ValueError("Duplicate verified demand dates found.")

    # Latest 90 calendar days, ending yesterday.
    yesterday = date.today() - timedelta(days=1)
    start_date = yesterday - timedelta(days=history_days - 1)

    history = history[
        (history["date"] >= pd.Timestamp(start_date))
        & (history["date"] <= pd.Timestamp(yesterday))
    ].sort_values("date")

    if len(history) < 2:
        raise ValueError(
            "Insufficient verified historical demand data."
        )

    # The verified pipeline should provide consecutive dates.
    expected_dates = pd.date_range(
        start=history["date"].min(),
        end=history["date"].max(),
        freq="D"
    )

    if not history["date"].reset_index(drop=True).equals(
        pd.Series(expected_dates)
    ):
        raise ValueError(
            "Verified historical demand contains missing dates."
        )

    daily_demand = history["demand"]

    average_daily_demand = float(daily_demand.mean())
    demand_std = float(daily_demand.std(ddof=1))

    if not math.isfinite(average_daily_demand):
        raise ValueError("Unable to calculate average daily demand.")

    if not math.isfinite(demand_std):
        raise ValueError("Unable to calculate demand variability.")

    protection_period = lead_time + review_period

    safety_stock = (
        service_level_z
        * demand_std
        * math.sqrt(protection_period)
    )

    maximum_stock = math.ceil(
        average_daily_demand * protection_period
        + safety_stock
    )

    return {
        "average_daily_demand": round(average_daily_demand, 2),
        "demand_std": round(demand_std, 2),
        "safety_stock": round(safety_stock, 2),
        "lead_time": lead_time,
        "review_period": review_period,
        "history_days": history_days,
        "maximum_stock": maximum_stock
    }

def calculate_reorder_recommendation(
    business_id,
    product_id,
    service_level_z=1.65
):

    # 1. Validate service level
    if service_level_z <= 0:
        raise ValueError("Service level factor must be positive.")

    # 2. Verify product belongs to business
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=business_id
    ).first()

    if not product:
        raise ValueError("Product not found.")

    # 3. Fetch inventory
    inventory = Inventory.query.filter_by(
        product_id=product_id
    ).first()

    if not inventory:
        raise ValueError("Inventory record not found.")

    current_stock = inventory.current_stock
    maximum_stock = inventory.maximum_stock
    lead_time = product.supplier_lead_time

    if lead_time is None or lead_time <= 0:
        raise ValueError("Invalid supplier lead time.")

    if current_stock is None or current_stock < 0:
        raise ValueError("Invalid current stock quantity.")

    if maximum_stock is not None and maximum_stock < 0:
        raise ValueError("Invalid maximum stock quantity.")
    # 4. Define required forecast dates
    start_date = date.today() + timedelta(days=1)

    expected_dates = [
        start_date + timedelta(days=day)
        for day in range(lead_time)
    ]

    end_date = expected_dates[-1]

    # 5. Fetch forecasts for supplier lead time
    forecast_records = (
        Forecast.query
        .filter(
            Forecast.product_id == product_id,
            Forecast.forecast_date >= start_date,
            Forecast.forecast_date <= end_date
        )
        .order_by(
            Forecast.forecast_date.asc(),
            Forecast.generated_at.desc(),
            Forecast.forecast_id.desc()
        )
        .all()
    )

    # Select only the latest forecast for each date
    latest_forecasts = {}

    for record in forecast_records:

        if record.forecast_date not in latest_forecasts:
            latest_forecasts[record.forecast_date] = record

    # Verify that every required date has a forecast
    if any(
        forecast_date not in latest_forecasts
        for forecast_date in expected_dates
    ):
        raise ValueError(
            "Insufficient forecast records for supplier lead time."
        )

    # 6. Calculate predicted demand
    predicted_demand = sum(
        float(latest_forecasts[forecast_date].predicted_demand)
        for forecast_date in expected_dates
    )

    # 7. Load historical sales
    sales_data = load_sales_data(business_id)

    if sales_data.empty:
        raise ValueError("No historical sales data available.")

    daily_data = prepare_verified_daily_demand(
        business_id=business_id,
        sales_data=sales_data,
        product_id=product_id
    )

    product_history = daily_data[
        daily_data["product_id"] == product_id
    ]

    if len(product_history) < 2:
        raise ValueError(
            "Insufficient historical demand data."
        )

    # 8. Calculate maximum stock from verified history
    maximum_stock_data = calculate_maximum_stock_from_verified_history(
        product_history=product_history,
        lead_time=lead_time,
        service_level_z=service_level_z,
        review_period=7
    )

    maximum_stock = maximum_stock_data["maximum_stock"]





    # 8. Use demand variability from the latest 90 days
    demand_std = maximum_stock_data["demand_std"]

    # 9. Calculate safety stock
    safety_stock = (
        service_level_z
        * demand_std
        * math.sqrt(lead_time)
    )

    # 10. Calculate reorder point
    reorder_point = predicted_demand + safety_stock

    # 11. Calculate required purchase quantity
    recommended_quantity = max(
        0,
        math.ceil(reorder_point - current_stock)
    )

    # 12. Check maximum stock capacity
    stock_after_reorder = (
        current_stock + recommended_quantity
    )

    if maximum_stock is not None:

        capacity_warning = (
            stock_after_reorder > maximum_stock
        )

        maximum_order_quantity = max(
            0,
            maximum_stock - current_stock
        )

    else:

        capacity_warning = None
        maximum_order_quantity = None

    # 13. Return recommendation
    return {
        "business_id": business_id,
        "product_id": product_id,
        "product_name": product.product_name,

        "current_stock": current_stock,
        "minimum_stock": inventory.minimum_stock,
        "maximum_stock": maximum_stock,

        "supplier_lead_time": lead_time,

        "predicted_demand": round(
            predicted_demand, 2
        ),

        "demand_std": round(
            demand_std, 2
        ),

        "safety_stock": round(
            safety_stock, 2
        ),

        "reorder_point": round(
            reorder_point, 2
        ),

        "recommended_quantity": recommended_quantity,

        "stock_after_reorder": stock_after_reorder,

        "maximum_order_quantity": maximum_order_quantity,

        "capacity_warning": capacity_warning
    }
