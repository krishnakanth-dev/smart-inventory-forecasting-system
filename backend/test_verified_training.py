import pandas as pd
from unittest.mock import patch

from app import create_app
from app.ml.train_model import train_models_for_business


app = create_app()

with app.app_context():

    print("\nTEST: Verified training protection")
    print("=" * 60)

    synthetic_sales = pd.DataFrame({
        "business_id": [5],
        "product_id": [1],
        "product_name": ["Test Product"],
        "sale_date": ["2026-12-25"],
        "daily_demand": [10]
    })

    with patch(
        "app.ml.train_model.load_sales_data",
        return_value=synthetic_sales
    ) as loader_mock, patch(
        "app.ml.train_model.prepare_verified_daily_demand",
        side_effect=ValueError(
            "Sales data has not been confirmed complete."
        )
    ) as verification_mock, patch(
        "app.ml.train_model.train_and_save_models",
        side_effect=AssertionError(
            "Model saving must not be reached in this test."
        )
    ) as save_mock:

        try:
            train_models_for_business(5)

        except ValueError as error:
            assert "has not been confirmed complete" in str(error), (
                f"Unexpected ValueError: {error}"
            )

            print("PASS: Training stopped due to unverified sales data.")

        else:
            raise AssertionError(
                "Training unexpectedly proceeded without verified data."
            )

        loader_mock.assert_called_once_with(5)
        verification_mock.assert_called_once()
        save_mock.assert_not_called()

    print("PASS: Synthetic sales data loaded.")
    print("PASS: Verified-data validation was reached.")
    print("PASS: Model-saving function was never called.")
    print("\nSUCCESS: Verified training protection test passed!")
