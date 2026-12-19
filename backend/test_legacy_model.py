from app.ml.model_manager import load_saved_model

try:
    load_saved_model(5, 21)
    print("ERROR: Legacy model was accepted")

except ValueError as error:
    print("PASS: Legacy model rejected")
    print("Reason:", error)

except Exception as error:
    print("UNEXPECTED ERROR:", type(error).__name__, error)
