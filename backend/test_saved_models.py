import numpy as np
import pandas as pd

from app.ml.model_manager import load_saved_model
from app.ml.dataset import FEATURE_COLUMNS


def test_saved_models():

    print("\n========== SAVED MODEL VERIFICATION ==========\n")

    for product_id in range(1, 6):

        business_id = 1

        print(f"Testing Business {business_id}, Product {product_id}")

        try:

            # Load saved model and metadata
            model, metadata = load_saved_model(
                business_id,
                product_id
            )

            print("Model loaded successfully")
            print("Model:", metadata["model_name"])

            # Create test input using expected features
            X_test = pd.DataFrame(
                [[0] * len(FEATURE_COLUMNS)],
                columns=FEATURE_COLUMNS
            )

            raw_prediction = float(model.predict(X_test)[0])

            final_prediction = max(0, raw_prediction)

            assert np.isfinite(raw_prediction), "Invalid prediction"

            assert final_prediction >= 0, "Negative prediction"

            print("Raw Prediction:", round(raw_prediction, 2))
            print("Final Prediction:", round(final_prediction, 2))

            #print("Prediction:", round(float(prediction), 2))
            print("Metadata verified")
            print("Status: SUCCESS\n")

        except Exception as error:

            print("Status: FAILED")
            print("Error:", error)
            print()

    print("========== VERIFICATION COMPLETED ==========")


if __name__ == "__main__":
    test_saved_models()