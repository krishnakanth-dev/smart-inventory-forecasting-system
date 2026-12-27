import pandas as pd


FEATURE_COLUMNS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "season",
    "is_month_start"
]


def prepare_training_data(featured_data, test_size=20):

    if not 0 < test_size:
        raise ValueError("test_size must be positive.")

    if featured_data.empty:
        raise ValueError("No feature data available.")

    training_results = []

    for (business_id, product_id), group in featured_data.groupby(
        ["business_id", "product_id"]
    ):

        group = group.sort_values("date").copy()

        # Preserve complete historical demand for recursive evaluation.
        history_data = group[
            ["date", "demand"]
        ].copy().reset_index(drop=True)

        # Remove rows with incomplete historical features.
        eligible_data = group.dropna(
            subset=FEATURE_COLUMNS + ["demand"]
        )

        if len(eligible_data) <= test_size:
            continue

        # Chronological split.
        split_index = len(eligible_data) - test_size

        train_data = eligible_data.iloc[:split_index]
        test_data = eligible_data.iloc[split_index:]

        training_results.append({
            "business_id": business_id,
            "product_id": product_id,
            "product_name": group["product_name"].iloc[0],

            "X_train": train_data[FEATURE_COLUMNS],
            "X_test": test_data[FEATURE_COLUMNS],

            "y_train": train_data["demand"],
            "y_test": test_data["demand"],

            "train_dates": train_data["date"],
            "test_dates": test_data["date"],

            # New field for recursive model evaluation.
            "history_data": history_data
        })

    return training_results