import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import GradientBoostingRegressor

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error
from sklearn.metrics import r2_score

from app.ml.dataset import FEATURE_COLUMNS


MIN_TRAINING_RECORDS = 15

EVALUATION_HORIZONS = [7, 14]

ORIGIN_STEP = 7


def create_feature_row(past_demand, current_date):

    month = current_date.month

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

    return pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS
    )


def create_models():

    return {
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


def get_evaluation_origins(total_records, horizon):

    first_origin = (
        14 + MIN_TRAINING_RECORDS
    )

    last_origin = total_records - horizon

    if first_origin > last_origin:
        return []

    origins = list(
        range(
            first_origin,
            last_origin + 1,
            ORIGIN_STEP
        )
    )

    # Include the latest possible evaluation origin.
    if not origins or origins[-1] != last_origin:
        origins.append(last_origin)

    return origins


def build_training_data(demand, dates, origin):

    features = []
    targets = []

    for position in range(14, origin):

        past_demand = demand.iloc[:position]

        current_date = dates.iloc[position]

        feature_row = create_feature_row(
            past_demand,
            current_date
        )

        features.append(
            feature_row.iloc[0].to_dict()
        )

        targets.append(
            demand.iloc[position]
        )

    X_train = pd.DataFrame(
        features,
        columns=FEATURE_COLUMNS
    )

    y_train = np.array(targets)

    return X_train, y_train


def recursive_forecast(model, history, dates, origin, horizon):

    predictions = []

    working_history = history.iloc[:origin].copy()

    for step in range(horizon):

        future_position = origin + step

        current_date = dates.iloc[future_position]

        features = create_feature_row(
            working_history,
            current_date
        )

        prediction = float(
            model.predict(features)[0]
        )

        prediction = max(0, prediction)

        predictions.append(prediction)

        # Append the prediction, not the actual future demand.
        working_history.loc[len(working_history)] = prediction

    return predictions


def evaluate_models(dataset):

    if "history_data" not in dataset:
        raise ValueError(
            "Complete historical demand is required "
            "for recursive model evaluation."
        )

    history_data = dataset["history_data"].copy()

    if history_data.empty:
        raise ValueError(
            "Historical demand data is empty."
        )

    history_data["date"] = pd.to_datetime(
        history_data["date"]
    )

    history_data = history_data.sort_values(
        "date"
    ).reset_index(drop=True)

    history_data["demand"] = pd.to_numeric(
        history_data["demand"],
        errors="raise"
    )

    if history_data["demand"].isna().any():
        raise ValueError(
            "Historical demand contains missing values."
        )

    if (history_data["demand"] < 0).any():
        raise ValueError(
            "Historical demand cannot be negative."
        )

    demand = history_data["demand"].reset_index(drop=True)

    dates = history_data["date"].reset_index(drop=True)

    if len(demand) < (
        14 + MIN_TRAINING_RECORDS + 7
    ):
        raise ValueError(
            "Insufficient historical data for recursive evaluation."
        )

    model_predictions = {
        "Linear Regression": [],
        "Random Forest": [],
        "Gradient Boosting": [],
        "Moving Average": []
    }

    actual_values = []

    total_origins = 0

    # Evaluate both 7-day and 14-day forecasting horizons.
    for horizon in EVALUATION_HORIZONS:

        origins = get_evaluation_origins(
            len(demand),
            horizon
        )

        for origin in origins:

            X_train, y_train = build_training_data(
                demand,
                dates,
                origin
            )

            if len(X_train) < MIN_TRAINING_RECORDS:
                continue

            models = create_models()

            # Train each ML model using data available
            # strictly before the evaluation origin.
            for model in models.values():
                model.fit(
                    X_train,
                    y_train
                )

            # Evaluate every model over the same future period.
            actual_values.extend(
                demand.iloc[
                    origin:origin + horizon
                ].tolist()
            )

            for model_name, model in models.items():

                predictions = recursive_forecast(
                    model,
                    demand,
                    dates,
                    origin,
                    horizon
                )

                model_predictions[model_name].extend(
                    predictions
                )

            # Moving Average recursive baseline.
            baseline_history = demand.iloc[
                :origin
            ].copy()

            baseline_predictions = []

            for step in range(horizon):

                prediction = float(
                    baseline_history.tail(7).mean()
                )

                prediction = max(0, prediction)

                baseline_predictions.append(
                    prediction
                )

                baseline_history.loc[
                    len(baseline_history)
                ] = prediction

            model_predictions["Moving Average"].extend(
                baseline_predictions
            )

            total_origins += 1

    if total_origins == 0 or not actual_values:
        raise ValueError(
            "No valid recursive evaluation origins were available."
        )

    actual_values = np.array(actual_values)

    results = []

    for model_name, predicted_values in model_predictions.items():

        predicted_values = np.array(
            predicted_values
        )

        if len(predicted_values) != len(actual_values):
            raise ValueError(
                f"Evaluation length mismatch for {model_name}."
            )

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

    print(
        f"Recursive evaluation completed: "
        f"{total_origins} evaluation origins, "
        f"{len(EVALUATION_HORIZONS)} horizons."
    )

    return pd.DataFrame(results).sort_values(
        by=["MAE", "RMSE"]
    ).reset_index(drop=True)