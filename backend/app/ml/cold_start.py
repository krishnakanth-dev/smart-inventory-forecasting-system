import pandas as pd


def estimate_demand_from_similar_products(
    target_product,
    similar_products,
    sales_data,
    target_sales_data=None,
    history_days=30,
    minimum_history_days=15
):
    """
    Estimate demand using verified daily demand records.

    sales_data and target_sales_data must already contain
    verified daily demand with columns:
    product_id, date, demand.
    """

    if not similar_products:
        raise ValueError(
            "No similar products found for demand estimation."
        )

    if sales_data.empty:
        raise ValueError(
            "Similar products do not have verified historical data."
        )

    target_price = float(target_product.unit_price)

    if target_price <= 0:
        raise ValueError("Target product price must be positive.")

    estimates = []

    # 1. Estimate demand from similar products.
    for similar_product in similar_products:

        product_history = sales_data[
            sales_data["product_id"] == similar_product.product_id
        ].copy()

        if product_history.empty:
            continue

        product_history = product_history.sort_values("date")

        recent_history = product_history.tail(history_days)

        if len(recent_history) < minimum_history_days:
            continue

        average_daily_demand = float(
            recent_history["demand"].mean()
        )

        similar_price = float(similar_product.unit_price)

        if similar_price <= 0:
            continue

        price_difference = (
            abs(target_price - similar_price) / target_price
        )

        price_weight = 1 / (1 + price_difference)

        estimates.append({
            "product_id": similar_product.product_id,
            "product_name": similar_product.product_name,
            "average_daily_demand": average_daily_demand,
            "price_weight": price_weight,
            "history_days": len(recent_history)
        })

    if not estimates:
        raise ValueError(
            "Similar products do not have enough verified "
            "historical demand."
        )

    # 2. Weighted similar-product demand.
    total_weight = sum(
        item["price_weight"] for item in estimates
    )

    similar_demand = sum(
        item["average_daily_demand"] * item["price_weight"]
        for item in estimates
    ) / total_weight

    # 3. Target product's own verified history.
    own_average_demand = None
    own_history_days = 0

    if (
        target_sales_data is not None
        and not target_sales_data.empty
    ):

        own_history = target_sales_data.sort_values("date")

        recent_own_history = own_history.tail(history_days)

        own_history_days = len(recent_own_history)

        if own_history_days > 0:
            own_average_demand = float(
                recent_own_history["demand"].mean()
            )

    # 4. Combine estimates.
    if own_average_demand is not None:

        own_weight = own_history_days / (
            own_history_days + 14
        )

        similar_weight = 1 - own_weight

        estimated_demand = (
            own_average_demand * own_weight
            + similar_demand * similar_weight
        )

        method = "Hybrid Forecast"

    else:

        estimated_demand = similar_demand

        method = "Similar Product Estimate"

    return {
        "average_daily_demand": round(
            max(0, estimated_demand), 2
        ),
        "method": method,
        "own_average_daily_demand": (
            round(own_average_demand, 2)
            if own_average_demand is not None
            else None
        ),
        "similar_average_daily_demand": round(
            similar_demand, 2
        ),
        "own_history_days": own_history_days,
        "similar_products_used": len(estimates),
        "similar_products": estimates
    }