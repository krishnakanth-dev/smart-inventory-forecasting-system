from app.ml.model_manager import load_saved_model

print("\nLEGACY MODEL REJECTION TEST")
print("=" * 50)

try:
    load_saved_model(5, 21)
    print("FAIL: Legacy model was accepted.")

except ValueError as error:
    expected_message = "not trained using the verified-data pipeline"

    if expected_message in str(error):
        print("PASS: Legacy model correctly rejected.")
        print("Reason:", error)
    else:
        print("FAIL: Unexpected ValueError.")
        print("Reason:", error)
        raise

except Exception as error:
    print("FAIL: Unexpected exception.")
    print(type(error).__name__, error)
    raise