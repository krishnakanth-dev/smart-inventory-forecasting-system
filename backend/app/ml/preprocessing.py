import numpy as np
import pandas as pd


def prepare_daily_demand(sales_data):

    """
    Prepare historical sales data for demand forecasting.

    Operations:
    1. Validate input data.
    2. Convert dates into datetime format.
    3. Aggregate multiple sales on the same day.
    4. Fill missing dates with zero demand.
    5. Return a clean daily demand dataset.
    """

    required_columns = [
        "business_id",
        "product_id",
        "product_name",
        "sale_date",
        "daily_demand"
    ]

    # Check for empty input
    if sales_data.empty:
        return pd.DataFrame(columns=[
            "business_id",
            "product_id",
            "product_name",
            "date",
            "demand"
        ])

    # Validate required columns
    missing_columns = [
        column for column in required_columns
        if column not in sales_data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = sales_data.copy()

    # Convert dates
    df["sale_date"] = pd.to_datetime(
        df["sale_date"],
        errors="raise"
    ).dt.normalize()

    # Convert demand into numeric values
    df["daily_demand"] = pd.to_numeric(
        df["daily_demand"],
        errors="raise"
    )

    # Validate demand
    if (
        df["daily_demand"].isna().any()
        or not np.isfinite(df["daily_demand"]).all()
        or (df["daily_demand"] < 0).any()
    ):
        raise ValueError(
            "Demand must contain finite, non-negative numeric values."
        )

    # Aggregate transactions by business, product and date
    df = (
        df.groupby(
            [
                "business_id",
                "product_id",
                "product_name",
                "sale_date"
            ],
            as_index=False
        )["daily_demand"]
        .sum()
    )

    processed_data = []

    # Process each product separately
    for (business_id, product_id, product_name), group in df.groupby(
        ["business_id", "product_id", "product_name"]
    ):

        group = group.sort_values("sale_date")

        # Generate continuous daily date range
        date_range = pd.date_range(
            start=group["sale_date"].min(),
            end=group["sale_date"].max(),
            freq="D"
        )

        # Fill missing dates with zero demand
        daily_series = (
            group.set_index("sale_date")["daily_demand"]
            .reindex(date_range, fill_value=0)
        )

        # Convert into records
        for current_date, demand in daily_series.items():

            processed_data.append({
                "business_id": business_id,
                "product_id": product_id,
                "product_name": product_name,
                "date": current_date,
                "demand": int(demand)
            })

    return pd.DataFrame(processed_data)