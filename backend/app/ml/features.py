
import pandas as pd


def create_features(processed_data):
    """
    Generate historical demand features for each product.

    Features include:
    - Lag features
    - Rolling averages
    - Calendar features
    - Weekend features
    - Seasonal features
    - Month-start indicator

    Each product is processed independently.
    """

    if processed_data.empty:
        return pd.DataFrame()

    required_columns = [
        "business_id",
        "product_id",
        "product_name",
        "date",
        "demand"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in processed_data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = processed_data.copy()

    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values(
        ["business_id", "product_id", "date"]
    ).reset_index(drop=True)

    # Generate features independently for each product.
    grouped = df.groupby(
        ["business_id", "product_id"],
        sort=False
    )

    # Lag features
    for lag in [1, 2, 3, 7, 14]:
        df[f"lag_{lag}"] = grouped["demand"].shift(lag)

    # Rolling average features
    df["rolling_mean_7"] = grouped["demand"].transform(
        lambda series: series.shift(1).rolling(7).mean()
    )

    df["rolling_mean_14"] = grouped["demand"].transform(
        lambda series: series.shift(1).rolling(14).mean()
    )

    # Calendar features
    df["day_of_week"] = df["date"].dt.day_of_week
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month

    # Weekend feature
    # Monday = 0, Saturday = 5, Sunday = 6
    df["is_weekend"] = (
        df["date"].dt.day_of_week >= 5
    ).astype(int)

    # Seasonal feature
    month = df["date"].dt.month

    df["season"] = month.map({
        1: 0, 2: 0, 11: 0, 12: 0,
        3: 1, 4: 1, 5: 1,
        6: 2, 7: 2, 8: 2, 9: 2,
        10: 3
    })

    # Beginning-of-month indicator
    df["is_month_start"] = (
        df["date"].dt.day <= 5
    ).astype(int)

    return df
