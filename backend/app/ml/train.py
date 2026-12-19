import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import GradientBoostingRegressor

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

from app.ml.dataset import FEATURE_COLUMNS


def evaluate_models(dataset):

    # Historical data available before testing begins.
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

    X_train = dataset["X_train"]
    y_train = dataset["y_train"]

    # Initialize models.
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

    # Walk-forward evaluation.
    for position in range(
        train_size,
        len(history)
    ):

        past_history = history.iloc[:position]

        actual_demand = history.iloc[position]["demand"]

        # Seven-day moving average baseline.
        moving_average = past_history["demand"].tail(7).mean()

        predictions["Moving Average"].append(
            moving_average
        )

        # Generate features using only past demand.
        past_demand = past_history["demand"]

        current_date = history.iloc[position]["date"]

        # Extract calendar information
        month = current_date.month

        # Map month to season
        season = {
            1: 0, 2: 0, 11: 0, 12: 0,
            3: 1, 4: 1, 5: 1,
            6: 2, 7: 2, 8: 2, 9: 2,
            10: 3
        }[month]

        # Generate all 13 prediction features
        features = {
            "lag_1": past_demand.iloc[-1],
            "lag_2": past_demand.iloc[-2],
            "lag_3": past_demand.iloc[-3],
            "lag_7": past_demand.iloc[-7],
            "lag_14": past_demand.iloc[-14],

            "rolling_mean_7": past_demand.tail(7).mean(),
            "rolling_mean_14": past_demand.tail(14).mean(),

            "day_of_week": current_date.dayofweek,
            "day_of_month": current_date.day,
            "month": month,

            "is_weekend": int(current_date.dayofweek >= 5),
            "season": season,
            "is_month_start": int(current_date.day <= 5)
        }

        input_data = pd.DataFrame(
            [features],
            columns=FEATURE_COLUMNS
        )

        for name, model in models.items():

            prediction = model.predict(input_data)[0]

            # Demand cannot be negative.
            predictions[name].append(
                max(0, prediction)
            )

        actual_values.append(actual_demand)

    actual_values = np.array(actual_values)

    results = []

    # Calculate evaluation metrics.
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

    return pd.DataFrame(results).sort_values(
        by="MAE"
    ).reset_index(drop=True)