
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from app.ml.data_loader import load_sales_data
from app.ml.preprocessing import prepare_daily_demand
from app.ml.features import create_features
from app.ml.dataset import prepare_training_data, FEATURE_COLUMNS


BUSINESS_ID = 1
RICE_PRODUCT_ID = 1
TEST_SIZE = 20
EXPONENTIAL_SMOOTHING_ALPHA = 0.3


def get_season(month):
    if month in [1, 2, 11, 12]:
        return 0
    elif month in [3, 4, 5]:
        return 1
    elif month in [6, 7, 8, 9]:
        return 2
    return 3


def create_future_features(past_demand, forecast_date):
    """Create the same 13 features used by the current ML pipeline."""

    date = pd.Timestamp(forecast_date)

    return {
        "lag_1": past_demand.iloc[-1],
        "lag_2": past_demand.iloc[-2],
        "lag_3": past_demand.iloc[-3],
        "lag_7": past_demand.iloc[-7],
        "lag_14": past_demand.iloc[-14],

        "rolling_mean_7": past_demand.tail(7).mean(),
        "rolling_mean_14": past_demand.tail(14).mean(),

        "day_of_week": date.day_of_week,
        "day_of_month": date.day,
        "month": date.month,

        "is_weekend": int(date.day_of_week >= 5),
        "season": get_season(date.month),
        "is_month_start": int(date.day <= 5),
    }


def calculate_metrics(actual, predicted):
    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": mean_squared_error(actual, predicted) ** 0.5,
        "R2": r2_score(actual, predicted),
    }


def evaluate_rice_methods():

    print("\nRICE FORECASTING METHOD COMPARISON")
    print("=" * 70)

    # 1. Load Business 1 sales
    sales_data = load_sales_data(BUSINESS_ID)

    if sales_data.empty:
        print("No sales data found.")
        return

    # 2. Prepare daily demand
    daily_data = prepare_daily_demand(sales_data)

    # 3. Generate the current 13 features
    featured_data = create_features(daily_data)

    # 4. Prepare the same chronological train/test split
    datasets = prepare_training_data(
        featured_data,
        test_size=TEST_SIZE
    )

    rice_data = next(
        (
            item for item in datasets
            if item["product_id"] == RICE_PRODUCT_ID
        ),
        None
    )

    if rice_data is None:
        print("Rice does not have enough eligible training data.")
        return

    X_train = rice_data["X_train"]
    y_train = rice_data["y_train"].reset_index(drop=True)

    y_test = rice_data["y_test"].reset_index(drop=True)
    train_dates = pd.to_datetime(
        rice_data["train_dates"]
).reset_index(drop=True)

    test_dates = pd.to_datetime(
        rice_data["test_dates"]
).reset_index(drop=True)

    print(f"Product: {rice_data['product_name']}")
    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test := y_test)}")
    print(f"Test period: {test_dates.min().date()} to {test_dates.max().date()}")

    # 5. Train ML models using training data only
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

    # 6. Combine training and test actual demand chronologically.
    # Test actual values are revealed only after each prediction.
    history = pd.concat(
        [
            pd.DataFrame({
                "date": train_dates,
                "demand": y_train
            }),
            pd.DataFrame({
                "date": test_dates,
                "demand": y_test
            })
        ],
        ignore_index=True
    ).sort_values("date").reset_index(drop=True)

    train_end_date = train_dates.max()

    # 7. Initialize Exponential Smoothing from training data only
    alpha = EXPONENTIAL_SMOOTHING_ALPHA

    smoothing_level = float(y_train.iloc[0])

    for actual_value in y_train.iloc[1:]:
        smoothing_level = (
            alpha * float(actual_value)
            + (1 - alpha) * smoothing_level
        )

    # Store predictions from each method
    predictions = {
        name: [] for name in models
    }

    predictions["Moving Average"] = []
    predictions["Last Value"] = []
    predictions["Seasonal Naive"] = []
    predictions["Exponential Smoothing"] = []

    # 8. Walk-forward one-step-ahead evaluation
    for index, row in history.iterrows():

        current_date = pd.Timestamp(row["date"])

        # Skip training dates
        if current_date <= train_end_date:
            continue

        past_rows = history.iloc[:index]
        past_demand = past_rows["demand"].reset_index(drop=True)

        actual_value = float(row["demand"])

        # Generate features using only past demand
        feature_values = create_future_features(
            past_demand,
            current_date
        )

        feature_row = pd.DataFrame(
            [feature_values],
            columns=FEATURE_COLUMNS
        )

        # ML predictions
        for name, model in models.items():
            prediction = float(model.predict(feature_row)[0])
            predictions[name].append(max(0, prediction))

        # Moving Average: average of previous 7 days
        moving_average = float(past_demand.tail(7).mean())
        predictions["Moving Average"].append(moving_average)

        # Last Value: previous day's demand
        last_value = float(past_demand.iloc[-1])
        predictions["Last Value"].append(last_value)

        # Seasonal Naive: demand from 7 days earlier
        seasonal_value = float(past_demand.iloc[-7])
        predictions["Seasonal Naive"].append(seasonal_value)

        # Exponential Smoothing: current smoothed level
        predictions["Exponential Smoothing"].append(
            max(0, smoothing_level)
        )

        # Update smoothing level only after making the prediction
        smoothing_level = (
            alpha * actual_value
            + (1 - alpha) * smoothing_level
        )

        # 9. Inspect daily prediction errors for Rice
    print("\nDAILY PREDICTION ERROR ANALYSIS")
    print("=" * 90)

    daily_comparison = pd.DataFrame({
        "Date": test_dates.dt.strftime("%Y-%m-%d"),
        "Actual": y_test,
        "Random Forest": predictions["Random Forest"],
        "Last Value": predictions["Last Value"],
    })

    daily_comparison["RF Error"] = (
        daily_comparison["Actual"] -
        daily_comparison["Random Forest"]
    ).abs()

    daily_comparison["Last Value Error"] = (
        daily_comparison["Actual"] -
        daily_comparison["Last Value"]
    ).abs()

    print(daily_comparison.round(2).to_string(index=False))

    print("\nERROR SUMMARY")
    print("-" * 90)

    print(
        "Random Forest total absolute error:",
        round(daily_comparison["RF Error"].sum(), 2)
    )

    print(
        "Last Value total absolute error:",
        round(daily_comparison["Last Value Error"].sum(), 2)
    )

    print(
        "Random Forest better prediction days:",
        (daily_comparison["RF Error"] <
         daily_comparison["Last Value Error"]).sum()
    )

    print(
        "Last Value better prediction days:",
        (daily_comparison["Last Value Error"] <
         daily_comparison["RF Error"]).sum()
    )

    # 9. Compare all methods
    print("\nRESULTS")
    print("=" * 70)
    print(
        f"{'Method':<25} {'MAE':>10} {'RMSE':>10} {'R2':>10}"
    )
    print("-" * 70)

    results = []

    for method, predicted_values in predictions.items():

        metrics = calculate_metrics(
            y_test,
            predicted_values
        )

        results.append({
            "Method": method,
            **metrics
        })

        print(
            f"{method:<25}"
            f"{metrics['MAE']:>10.3f}"
            f"{metrics['RMSE']:>10.3f}"
            f"{metrics['R2']:>10.3f}"
        )

    # 10. Rank methods by MAE
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("MAE")

    print("\nRANKING BY MAE (LOWER IS BETTER)")
    print("=" * 70)

    for rank, (_, result) in enumerate(
        results_df.iterrows(),
        start=1
    ):
        print(
            f"{rank}. {result['Method']} "
            f"- MAE: {result['MAE']:.3f}, "
            f"RMSE: {result['RMSE']:.3f}, "
            f"R2: {result['R2']:.3f}"
        )

    print("\nEvaluation completed.")
    print("No saved production models were modified.")


if __name__ == "__main__":
    evaluate_rice_methods()
