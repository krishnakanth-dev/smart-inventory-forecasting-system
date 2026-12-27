import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import GradientBoostingRegressor

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data


# Original 10 features
ORIGINAL_FEATURES = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "day_of_week",
    "day_of_month",
    "month"
]


# Updated 13 features
UPDATED_FEATURES = ORIGINAL_FEATURES + [
    "is_weekend",
    "season",
    "is_month_start"
]


def evaluate_feature_set(dataset, feature_columns):

    history = pd.concat([
        pd.DataFrame({
            "date": dataset["train_dates"].values,
            "demand": dataset["y_train"].values
        }),
        pd.DataFrame({
            "date": dataset["test_dates"].values,
            "demand": dataset["y_test"].values
        })
    ]).reset_index(drop=True)

    train_size = len(dataset["X_train"])

    X_train = dataset["X_train"][feature_columns]
    y_train = dataset["y_train"]

    models = {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_split=4,
            min_samples_leaf=2,
            random_state=42
        ),

        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            random_state=42
        )
    }

    for model in models.values():
        model.fit(X_train, y_train)

    predictions = {
        name: [] for name in models
    }

    predictions["Moving Average"] = []

    actual_values = []

    for position in range(train_size, len(history)):

        past_history = history.iloc[:position]

        past_demand = past_history["demand"]

        actual_demand = history.iloc[position]["demand"]

        current_date = pd.Timestamp(
            history.iloc[position]["date"]
        )

        # Moving Average baseline
        predictions["Moving Average"].append(
            past_demand.tail(7).mean()
        )

        month = current_date.month

        season = {
            1: 0, 2: 0, 11: 0, 12: 0,
            3: 1, 4: 1, 5: 1,
            6: 2, 7: 2, 8: 3, 9: 3,
            10: 4
        }

        # IMPORTANT:
        # Use the same seasonal mapping as features.py.
        season = {
            1: 0, 2: 0, 11: 0, 12: 0,
            3: 1, 4: 1, 5: 1,
            6: 2, 7: 2, 8: 2, 9: 2,
            10: 3
        }[month]

        features = {
            "lag_1": past_demand.iloc[-1],
            "lag_2": past_demand.iloc[-2],
            "lag_3": past_demand.iloc[-3],
            "lag_7": past_demand.iloc[-7],
            "lag_14": past_demand.iloc[-14],

            "rolling_mean_7": past_demand.tail(7).mean(),
            "rolling_mean_14": past_demand.tail(14).mean(),

            "day_of_week": current_date.day_of_week,
            "day_of_month": current_date.day,
            "month": month,

            "is_weekend": int(current_date.day_of_week >= 5),
            "season": season,
            "is_month_start": int(current_date.day <= 5)
        }

        input_data = pd.DataFrame(
            [features],
            columns=feature_columns
        )

        for name, model in models.items():

            prediction = model.predict(input_data)[0]

            predictions[name].append(
                max(0, prediction)
            )

        actual_values.append(actual_demand)

    actual_values = np.array(actual_values)

    results = []

    for model_name, predicted_values in predictions.items():

        predicted_values = np.array(predicted_values)

        mae = mean_absolute_error(
            actual_values,
            predicted_values
        )

        rmse = np.sqrt(
            mean_squared_error(
                actual_values,
                predicted_values
            )
        )

        r2 = r2_score(
            actual_values,
            predicted_values
        )

        results.append({
            "model": model_name,
            "MAE": round(mae, 3),
            "RMSE": round(rmse, 3),
            "R2": round(r2, 3)
        })

    return results


def compare_feature_sets(business_id):

    print("\nFEATURE COMPARISON")
    print("=" * 70)

    sales_data = load_sales_data(business_id)

    processed_data = prepare_daily_demand(sales_data)

    featured_data = create_features(processed_data)

    datasets = prepare_training_data(
        featured_data,
        test_size=20
    )

    if not datasets:
        raise ValueError("No eligible products for comparison.")

    all_results = []

    for dataset in datasets:

        product_name = dataset["product_name"]

        print(f"\nProduct: {product_name}")
        print("-" * 70)

        for version, columns in [
            ("Original 10 Features", ORIGINAL_FEATURES),
            ("Updated 13 Features", UPDATED_FEATURES)
        ]:

            results = evaluate_feature_set(
                dataset,
                columns
            )

            for result in results:

                result["product"] = product_name
                result["feature_version"] = version

                all_results.append(result)

        product_results = pd.DataFrame([
            result for result in all_results
            if result["product"] == product_name
        ])

        print(
            product_results[
                ["feature_version", "model", "MAE", "RMSE", "R2"]
            ].to_string(index=False)
        )

    return pd.DataFrame(all_results)
