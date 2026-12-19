
from datetime import date, timedelta

import pandas as pd

from app.models import Product, SalesDataCompleteness


def prepare_verified_daily_demand(business_id, sales_data, product_id=None):
    """
    Prepare demand using consecutive verified business dates.

    Recorded sales = actual demand.
    Confirmed date without sales = zero demand.
    Unverified date = missing data.

    Includes registered products even if they have no sales records.
    """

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

    # Load registered products, not just products with sales.
    products_query = Product.query.filter_by(
        business_id=business_id
    )

    if product_id is not None:
        products_query = products_query.filter_by(
            product_id=product_id
        )

    products = products_query.all()

    if not products:
        raise ValueError(
            "No registered products found for this business."
        )

    # Prepare historical sales.
    df = sales_data.copy()

    if not df.empty:
        df["sale_date"] = pd.to_datetime(
            df["sale_date"]
        ).dt.date

    processed_data = []

    for product in products:

        # Do not create demand records before the product existed.
        product_created_date = product.created_at.date()

        product_start_date = max(
            start_date,
            product_created_date
        )

        product_dates = [
            current_date
            for current_date in verified_dates
            if current_date.date() >= product_start_date
        ]

        product_sales = df[
            (df["product_id"] == product.product_id)
            & (df["sale_date"] >= product_start_date)
            & (df["sale_date"] <= yesterday)
        ] if not df.empty else pd.DataFrame()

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
