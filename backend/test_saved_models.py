from app.ml.model_manager import load_saved_model


def test_saved_models():

    print("\n========== LEGACY SAVED MODEL VERIFICATION ==========\n")

    business_id = 1
    expected_message = "not trained using the verified-data pipeline"

    passed = 0
    failed = 0

    for product_id in range(1, 6):

        print(f"Testing Business {business_id}, Product {product_id}")

        try:
            load_saved_model(business_id, product_id)

            print("FAIL: Legacy model was accepted.")
            failed += 1

        except ValueError as error:

            if expected_message in str(error):
                print("PASS: Legacy model correctly rejected.")
                passed += 1
            else:
                print("FAIL: Unexpected ValueError:", error)
                failed += 1

        except Exception as error:

            print("FAIL: Unexpected exception:", type(error).__name__, error)
            failed += 1

        print()

    print("========== VERIFICATION SUMMARY ==========")
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        raise AssertionError("Some legacy model checks failed.")

    print("SUCCESS: All five legacy models correctly rejected.")


if __name__ == "__main__":
    test_saved_models()