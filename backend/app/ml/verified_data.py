from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.models import Product, SalesDataCompleteness


def prepare_verified_daily_demand(business_id, sales_data, product_id=None):
    """
    Prepare demand using consecutive verified business dates.

    Recorded sales = actual demand.
    Confirmed date without sales = zero demand.
    Unverified dates = missing data.

    Includes registered products even if they have no sales records.
    Validates sales data before processing.
    """

    # Validate the input DataFrame.
    if not isinstance(sales_data, pd.DataFrame):
        raise ValueError("Sales data must be a pandas DataFrame.")

    required_columns = {
        "business_id",
        "product_id",
        "sale_date",
        "daily_demand"
    }

    missing_columns = required_columns - set(sales_data.columns)

    if missing_columns:
        raise ValueError(
            f"Sales data is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    df = sales_data.copy()

    if not df.empty:

        # Validate business IDs.
        business_ids = pd.to_numeric(
            df["business_id"],
            errors="coerce"
        )

        if (
            business_ids.isna().any()
            or not np.isfinite(business_ids).all()
            or (business_ids <= 0).any()
            or (business_ids % 1 != 0).any()
        ):
            raise ValueError(
                "Sales data contains invalid business IDs."
            )

        if (business_ids != business_id).any():
            raise ValueError(
                "Sales data contains records belonging to another business."
            )

        # Validate product IDs.
        product_ids = pd.to_numeric(
            df["product_id"],
            errors="coerce"
        )

        if (
            product_ids.isna().any()
            or not np.isfinite(product_ids).all()
            or (product_ids <= 0).any()
            or (product_ids % 1 != 0).any()
        ):
            raise ValueError(
                "Sales data contains invalid product IDs."
            )

        df["product_id"] = product_ids.astype(int)

        # Validate sale dates.
        try:
            parsed_dates = pd.to_datetime(
                df["sale_date"],
                errors="raise"
            )
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(
                "Sales data contains invalid sale dates."
            ) from exc

        if parsed_dates.isna().any():
            raise ValueError(
                "Sales data contains missing sale dates."
            )

        df["sale_date"] = parsed_dates.dt.date

        # Validate demand.
        demand = pd.to_numeric(
            df["daily_demand"],
            errors="coerce"
        )

        if (
            demand.isna().any()
            or not np.isfinite(demand).all()
            or (demand < 0).any()
        ):
            raise ValueError(
                "Demand must contain finite, non-negative numeric values."
            )

        df["daily_demand"] = demand

    yesterday = date.today() - timedelta(days=1)

    # Get business dates explicitly confirmed as complete.
    records = SalesDataCompleteness.query.filter(
        SalesDataCompleteness.business_id == business_id,
        SalesDataCompleteness.is_complete.is_(True),
        SalesDataCompleteness.sales_date <= yesterday
    ).all()

    complete_dates = {
        record.sales_date for record in records
    }

    if yesterday not in complete_dates:
        raise ValueError(
            f"Sales data for {yesterday} has not been confirmed complete. "
            "Confirm yesterday's sales data first."
        )

    # Find the latest continuous sequence of verified dates.
    start_date = yesterday

    while start_date - timedelta(days=1) in complete_dates:
        start_date -= timedelta(days=1)

    verified_dates = pd.date_range(
        start=start_date,
        end=yesterday,
        freq="D"
    )

    # Load all registered products for this business.
    products = Product.query.filter_by(
        business_id=business_id
    ).all()

    if not products:
        raise ValueError(
            "No registered products found for this business."
        )

    # Validate that every sale belongs to a registered product.
    registered_product_ids = {
        product.product_id for product in products
    }

    if not df.empty:
        unknown_products = set(df["product_id"]) - registered_product_ids

        if unknown_products:
            raise ValueError(
                "Sales data contains product IDs not registered "
                "under this business."
            )

    # Apply the optional product filter after business validation.
    if product_id is not None:
        products = [
            product for product in products
            if product.product_id == product_id
        ]

        if not products:
            raise ValueError(
                "No registered products found for this business."
            )

    processed_data = []

    for product in products:

        # Determine when the product's verified history can begin.
        if product.created_at is not None:
            product_created_date = product.created_at.date()
        else:
            product_created_date = start_date

        # Only sales inside the consecutive verified period
        # can establish an earlier historical start date.
        verified_product_sales = (
            df[
                (df["product_id"] == product.product_id)
                & (df["sale_date"] >= start_date)
                & (df["sale_date"] <= yesterday)
            ]
            if not df.empty
            else df.iloc[0:0].copy()
        )

        # Accept historical sales that predate registration.
        if not verified_product_sales.empty:
            earliest_verified_sale = verified_product_sales[
                "sale_date"
            ].min()

            product_start_date = min(
                product_created_date,
                earliest_verified_sale
            )
        else:
            product_start_date = max(
                start_date,
                product_created_date
            )

        product_dates = [
            current_date
            for current_date in verified_dates
            if current_date.date() >= product_start_date
        ]

        product_sales = verified_product_sales[
            verified_product_sales["sale_date"] >= product_start_date
        ]
        if not product_sales.empty:
            daily_sales = (
                product_sales.groupby("sale_date")["daily_demand"]
                .sum()
            )
        else:
            daily_sales = {}

        for current_date in product_dates:

            current_day = current_date.date()

            demand = daily_sales.get(current_day, 0)

            processed_data.append({
                "business_id": business_id,
                "product_id": product.product_id,
                "product_name": product.product_name,
                "date": current_date,
                "demand": int(demand)
            })

    result = pd.DataFrame(processed_data)

    if result.empty:
        raise ValueError(
            "No verified historical demand records are available."
        )

    return result.sort_values(
        ["business_id", "product_id", "date"]
    ).reset_index(drop=True)
